// Digitz's waves: 112 single-cycle waves built from formulas when the first instance loads (number 95, DRAWN, belongs
// to each instance and is written by the DRAW page), and the sample ROM read from Content/digitz.rom (printed by
// tools/make_rom.py from renders of our own instruments). Original code, waves and samples (MIT); nothing is copied from
// any instrument's ROM. Everything here runs in the constructor, never in process().
//
// A cyclic wave is kept as eighteen tables, one every half octave, each with only the harmonics that fit under half the
// sample rate for the notes that read it, so nothing folds back; it is read through four points. RAW is one more copy
// read the old way: 128 points, 8 bits, no smoothing (the 8 Bit machine and Grain).
#pragma once
#include "dg_params.h"
#include "mpc_resources.h"
#include <cmath>
#include <cstdint>
#include <cstring>
#include <memory>
#include <vector>

namespace dg {
constexpr int NLEV = 18, HMAX = 512, RAWN = 128, RAWLEVEL = 6;
constexpr float kCycleRms = 0.112f;                 // a sampled zone's loudness, so the two kinds mix

struct Cycles {
    std::vector<float> data;
    float raw[kCycles][RAWN];
    int offset[NLEV], shift[NLEV], stride = 0;
    static int sizeOf(int k) { return k < 2 ? 4096 : k < 4 ? 2048 : k < 6 ? 1024 : 512; }
    static int harmonics(int k) {
        static const int h[NLEV] = {HMAX, 362, 256, 181, 128, 90, 64, 45, 32, 22, 16, 11, 8, 5, 4, 3, 2, 1};
        return h[k];
    }
    const float* at(int wave, int level) const { return data.data() + size_t(wave) * stride + offset[level] + 1; }

    static void fft(double* re, double* im, int n, int sign) {          // in place, n a power of two
        for (int i = 1, j = 0; i < n; i++) {
            int bit = n >> 1;
            for (; j & bit; bit >>= 1) j ^= bit;
            j ^= bit;
            if (i < j) { std::swap(re[i], re[j]); std::swap(im[i], im[j]); }
        }
        for (int len = 2; len <= n; len <<= 1) {
            double ang = sign * 6.283185307179586 / len, wr = std::cos(ang), wi = std::sin(ang);
            for (int i = 0; i < n; i += len) {
                double cr = 1, ci = 0;
                for (int k = 0; k < len / 2; k++) {
                    int a = i + k, b = a + len / 2;
                    double xr = re[b] * cr - im[b] * ci, xi = re[b] * ci + im[b] * cr;
                    re[b] = re[a] - xr; im[b] = im[a] - xi; re[a] += xr; im[a] += xi;
                    double nr = cr * wr - ci * wi; ci = cr * wi + ci * wr; cr = nr;
                }
            }
        }
    }

    // One wave: x(t) = sum of C[h] cos(2 pi h t) + S[h] sin(2 pi h t)
    struct Spec {
        double C[HMAX + 1], S[HMAX + 1];
        uint32_t seed = 1;
        void clear() { for (int h = 0; h <= HMAX; h++) C[h] = S[h] = 0; }
        void s(int h, double a) { if (h >= 1 && h <= HMAX) S[h] += a; }
        void c(int h, double a) { if (h >= 1 && h <= HMAX) C[h] += a; }
        double rnd() { seed = seed * 1664525u + 1013904223u; return (seed >> 8) * (1.0 / 16777216.0); }
        void any(int h, double a) { double p = 6.283185307179586 * rnd(); c(h, a * std::cos(p)); s(h, a * std::sin(p)); }
        void list(std::initializer_list<std::pair<int, double>> l) { for (auto& q : l) s(q.first, q.second); }
        void row(std::initializer_list<double> l) { int h = 1; for (double a : l) s(h++, a); }              // harmonics 1, 2, 3 ...
        void db(std::initializer_list<double> l) { int h = 1; for (double a : l) { any(h, std::pow(10.0, -a / 20)); h++; } }
        template <class F> void sum(F weight, int top = HMAX) { for (int h = 1; h <= top; h++) s(h, weight(h)); }
        template <class F> void drawn(F shape) {                         // drawn in time (4096 points), then analysed
            static const int N = 4096;
            std::vector<double> re(N), im(N, 0.0);
            for (int n = 0; n < N; n++) re[n] = shape((n + 0.5) / N);
            fft(re.data(), im.data(), N, -1);
            for (int h = 1; h <= HMAX; h++) { C[h] = 2 * re[h] / N; S[h] = -2 * im[h] / N; }
        }
    };

    static void recipe(int w, Spec& z) {
        const double pi = 3.14159265358979323846;
        auto bump = [](double h, double at, double wide) { double d = (h - at) / wide; return std::exp(-d * d); };
        auto pulse = [&](double duty) { for (int h = 1; h <= HMAX; h++) z.c(h, std::sin(pi * h * duty) / h); };
        auto vowel = [&](double f1, double f2, double f3, double a2, double a3, double roll) {
            z.sum([&](int h) { return (0.05 + bump(h, f1, 1.0 + 0.11 * f1) + a2 * bump(h, f2, 1.2 + 0.09 * f2) + a3 * bump(h, f3, 1.6 + 0.09 * f3)) * std::pow(double(h), -roll); }, 100);
        };
        auto bent = [&](double ratio, double depth, double fb) {         // a sine bent by another
            z.drawn([&](double t) { double m = std::sin(2 * pi * ratio * t); m = std::sin(2 * pi * ratio * t + fb * m); return std::sin(2 * pi * t + depth * m); });
        };
        auto synced = [&](double r) { z.drawn([&](double t) { double p = t * r; p -= std::floor(p); return (1 - 2 * p) * (1 - 0.35 * t); }); };
        z.clear();
        z.seed = 1031u * uint32_t(w + 1);
        switch (w) {
        // ---- plain ----
        case 0: z.s(1, 1); break;
        case 1: for (int h = 1; h <= HMAX; h += 2) z.s(h, ((h / 2) & 1 ? -1.0 : 1.0) / (double(h) * h)); break;
        case 2: z.sum([](int h) { return 1.0 / h; }); break;
        case 3: for (int h = 1; h <= HMAX; h += 2) z.s(h, 1.0 / h); break;
        case 4: pulse(1.0 / 3); break;
        case 5: pulse(0.25); break;
        case 6: pulse(0.12); break;
        case 7: pulse(0.05); break;
        case 8: z.sum([](int h) { return std::pow(double(h), -1.5); }); break;
        case 9: z.sum([](int h) { return 1.0 / h / (1 + std::pow(h / 9.0, 2.0)); }, 256); break;
        case 10: z.sum([](int h) { return 1.0 / h / (1 + std::pow(h / 4.0, 2.0)); }, 128); break;
        case 11: z.sum([](int h) { return (h == 1 ? 2.2 : h == 2 ? 1.5 : 1.0) / h; }); break;
        // ---- few harmonics, peaks ----
        case 12: z.sum([](int h) { return 1.0 / h; }, 4); break;
        case 13: z.sum([](int h) { return 1.0 / h; }, 8); break;
        case 14: z.sum([](int h) { return 1.0 / h; }, 16); break;
        case 15: z.sum([](int h) { return 1.0 / h; }, 32); break;
        case 16: for (int h = 1; h <= 3; h += 2) z.s(h, 1.0 / h); break;
        case 17: for (int h = 1; h <= 7; h += 2) z.s(h, 1.0 / h); break;
        case 18: for (int h = 1; h <= 15; h += 2) z.s(h, 1.0 / h); break;
        case 19: z.s(1, 1); for (int h = 2; h <= 128; h += 2) z.s(h, 1.1 / h); break;
        case 20: z.sum([&](int h) { return (0.45 + 3.2 * bump(h, 5, 1.4)) / h; }, 256); break;
        case 21: z.sum([&](int h) { return (0.45 + 4.0 * bump(h, 10, 2.0)) / h; }, 256); break;
        case 22: z.sum([&](int h) { return (0.45 + 5.0 * bump(h, 20, 3.2)) / h; }, 256); break;
        case 23: z.sum([&](int h) { return (0.35 + 2.6 * bump(h, 4, 1.0) + 5.5 * bump(h, 17, 2.4)) / h; }, 256); break;
        // ---- organs ----
        case 24: z.list({{1, 1}, {2, .8}, {3, .55}}); break;
        case 25: z.list({{1, .9}, {2, 1}, {4, .8}, {8, .5}}); break;
        case 26: z.list({{1, 1}, {3, .8}, {4, .3}, {6, .5}}); break;
        case 27: z.list({{1, .8}, {2, .8}, {3, .8}, {4, .8}, {6, .7}, {8, .7}, {10, .55}, {12, .5}, {16, .5}}); break;
        case 28: z.list({{1, 1}, {2, .1}, {8, .35}, {16, .22}}); break;
        case 29: z.list({{2, 1}, {3, .9}, {6, .35}}); break;
        case 30: z.row({1, .02, .28, .01, .09, .01, .03}); break;
        case 31: z.row({1, .55, .30, .20, .12, .08, .05, .03, .02}); break;
        case 32: z.sum([](int h) { return (h & 1 ? 1.0 : 0.45) * std::pow(double(h), -0.25) * std::exp(-h / 14.0); }, 80); break;
        case 33: z.list({{1, 1}, {2, .7}, {3, .3}, {4, .55}, {6, .35}, {8, .45}, {12, .3}, {16, .3}, {24, .16}}); break;
        case 34: z.list({{1, 1}, {2, .5}, {3, .12}, {4, .4}, {5, .06}, {8, .2}}); break;
        case 35: z.list({{1, .7}, {2, .75}, {3, .45}, {4, .6}, {5, .3}, {6, .35}, {7, .2}, {8, .4}, {9, .12}, {10, .16}, {12, .18}, {16, .14}}); break;
        // ---- strings and keys: levels in dB down ----
        case 36: z.db({3, 0, 1, 4, 6, 7, 14, 10, 12, 14, 15, 18, 19, 26, 22, 24, 26, 27, 29, 30, 32, 34, 36, 38}); break;
        case 37: z.db({0, 9, 16, 21, 27, 33, 40, 44}); break;
        case 38: z.db({0, 13, 24, 34, 44, 60, 28, 60, 60, 60, 60, 60, 60, 60, 38}); break;
        case 39: z.db({0, 4, 9, 13, 12, 18, 20, 24, 23, 28, 31, 35, 36}); break;
        case 40: z.db({5, 1, 0, 2, 5, 3, 7, 12, 9, 8, 11, 16, 13, 14, 18, 24, 19, 20, 23, 27, 24, 26, 28, 34, 30, 31, 33}); break;
        case 41: z.db({9, 4, 2, 0, 1, 3, 2, 5, 4, 7, 6, 9, 10, 9, 12, 13, 12, 15, 17, 16, 19, 21, 20, 24, 25, 26, 28, 29, 31, 33, 34, 36}); break;
        case 42: z.db({0, 5, 11, 12, 19, 22, 23, 29, 33, 34, 38, 42}); break;
        case 43: z.db({2, 0, 3, 5, 8, 7, 12, 14, 13, 17, 19, 20, 24, 25, 27, 30, 31, 34}); break;
        case 44: z.db({0, 2, 7, 12, 16, 19, 25, 29, 32, 37}); break;
        case 45: z.db({0, 4, 5, 9, 8, 7, 9, 13, 12, 11, 14, 17, 16, 18, 20, 22, 21, 25, 26, 28}); break;
        case 46: z.sum([&](int h) { return (0.55 + 0.9 * bump(h, 3, 1.2) + 0.8 * bump(h, 8, 2.2) + 0.5 * bump(h, 14, 3)) * std::pow(double(h), -0.95); }, 120); break;
        case 47: z.sum([&](int h) { return (0.5 + 1.2 * bump(h, 6, 1.6) + 1.6 * bump(h, 13, 3) + 1.1 * bump(h, 26, 5)) * std::pow(double(h), -0.85); }, 200); break;
        // ---- winds and voices ----
        case 48: z.sum([&](int h) { return std::pow(double(h), -0.35) * std::exp(-h / 9.0); }, 80); break;
        case 49: z.sum([&](int h) { return std::exp(-(h - 1) / 2.3); }, 30); break;
        case 50: z.sum([&](int h) { return (0.4 + bump(h, 5, 4)) * std::exp(-h / 20.0); }, 120); break;
        case 51: z.db({3, 0, 2, 3, 7, 5, 9, 12, 10, 13, 15, 14, 18, 20, 21, 24, 25, 27, 30, 31}); break;
        case 52: z.sum([](int h) { return (h & 1 ? 1.0 : 0.04 + 0.022 * h) * std::pow(double(h), -0.55) * std::exp(-h / 13.0); }, 60); break;
        case 53: z.db({9, 5, 0, 1, 4, 9, 12, 14, 13, 17, 19, 22, 24, 27, 30}); break;
        case 54: z.db({0, 8, 16, 26, 33, 40}); break;
        case 55: vowel(4.6, 7.2, 17.0, 0.60, 0.18, 0.15); break;
        case 56: vowel(3.0, 12.5, 17.0, 0.45, 0.30, 0.15); break;
        case 57: vowel(1.8, 15.0, 19.5, 0.35, 0.22, 0.15); break;
        case 58: vowel(2.9, 5.2, 16.5, 0.50, 0.08, 0.20); break;
        case 59: vowel(1.9, 4.6, 15.5, 0.26, 0.05, 0.30); break;
        // ---- bells and metal ----
        case 60: z.list({{1, 1}, {3, .3}, {4, .5}, {6, .2}, {9, .35}, {13, .22}, {18, .15}}); break;
        case 61: z.list({{1, .7}, {2, .15}, {5, .9}, {8, .5}, {11, .4}, {17, .25}, {24, .15}}); break;
        case 62: z.list({{1, .5}, {4, .4}, {7, 1}, {10, .5}, {15, .4}, {21, .3}, {30, .15}}); break;
        case 63: z.list({{1, .5}, {6, 1}, {10, .4}, {16, .35}, {22, .2}}); break;
        case 64: z.list({{1, 1}, {5, .4}, {12, .3}, {21, .16}, {34, .08}}); break;
        case 65: z.list({{1, 1}, {2, .08}, {15, .25}, {16, .08}}); break;
        case 66: z.list({{1, 1}, {4, .4}, {10, .14}}); break;
        case 67: z.list({{1, .8}, {2, .3}, {3, .55}, {5, .3}, {7, .6}, {11, .4}, {16, .3}, {23, .2}}); break;
        case 68: z.list({{1, 1}, {2, .7}, {3, .15}, {4, .4}, {5, .1}, {8, .22}, {12, .08}}); break;
        case 69: z.list({{2, .5}, {5, .7}, {7, 1}, {11, .8}, {13, .5}, {17, .5}, {19, .3}, {23, .25}, {29, .18}}); break;
        case 70: z.list({{1, .9}, {8, .5}, {9, .3}, {19, .3}, {20, .2}, {37, .12}}); break;
        case 71: z.s(1, .5); for (int h = 12; h <= 60; h += 7) z.any(h, 3.2 / h); break;
        // ---- digital ----
        case 72: for (int h = 1; h <= 160; h += 3) z.s(h, 1 / std::sqrt(double(h))); break;
        case 73: for (int h = 1; h <= 160; h += 4) z.s(h, 1 / std::sqrt(double(h))); break;
        case 74: for (int h = 1; h <= 160; h += 5) z.s(h, 1 / std::sqrt(double(h))); break;
        case 75: for (int h = 1; h <= 256; h *= 2) z.s(h, std::pow(double(h), -0.4)); break;
        case 76: for (int h : {2, 3, 6, 9, 12, 18, 24, 36, 48}) z.s(h, std::pow(double(h), -0.55)); break;
        case 77: for (int h : {1, 2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97}) z.s(h, std::pow(double(h), -0.7)); break;
        case 78: for (int h : {1, 2, 3, 5, 8, 13, 21, 34, 55, 89}) z.s(h, std::pow(double(h), -0.5)); break;
        case 79: z.s(1, .5); for (int h = 7; h <= 14; h++) z.s(h, h & 1 ? .28 : -.28); break;
        case 80: z.s(1, .4); for (int h = 18; h <= 34; h++) z.s(h, h & 1 ? .2 : -.2); break;
        case 81: z.list({{1, 1}, {8, .3}, {9, .45}, {10, .3}, {17, .2}, {18, .3}, {19, .2}}); break;
        case 82: z.s(1, .35); for (int h = 16; h <= 110; h++) z.any(h, 0.12); break;
        case 83: for (int h = 1; h <= HMAX; h += 2) z.s(h, (h % 4 == 3 ? 0.12 : 1.0) / h); break;
        // ---- bent and rough ----
        case 84: bent(1, 1.4, 0); break;
        case 85: bent(2, 1.8, 0); break;
        case 86: bent(3, 2.2, 0); break;
        case 87: bent(5, 2.6, 0.3); break;
        case 88: bent(7, 3.4, 0.8); break;
        case 89: synced(2.3); break;
        case 90: synced(3.4); break;
        case 91: synced(5.6); break;
        case 92: z.drawn([](double t) { return 1 - 2 * (std::floor(t * 8) + 0.5) / 8; }); break;
        case 93: z.drawn([&](double t) { return std::floor(2 * std::sin(2 * pi * t) + 0.5) / 2; }); break;
        case 94: for (int h = 1; h <= 96; h++) z.any(h, z.rnd() / std::sqrt(double(h))); break;
        // ---- added in 0.2.0: narrow peaks on a buzz, rough voices, digital rows ----
        case 96: z.sum([&](int h) { return (0.10 + 1.6 * bump(h, 3, 0.8)) / std::sqrt(double(h)); }, 60); break;
        case 97: z.sum([&](int h) { return (0.10 + 1.9 * bump(h, 5, 1.0)) / std::sqrt(double(h)); }, 80); break;
        case 98: z.sum([&](int h) { return (0.09 + 2.2 * bump(h, 8, 1.2)) / std::sqrt(double(h)); }, 100); break;
        case 99: z.sum([&](int h) { return (0.08 + 2.6 * bump(h, 12, 1.6)) / std::sqrt(double(h)); }, 120); break;
        case 100: z.sum([&](int h) { return (0.07 + 3.0 * bump(h, 18, 2.2)) / std::sqrt(double(h)); }, 140); break;
        case 101: vowel(3.4, 6.4, 21.0, 0.85, 0.45, 0.05); break;
        case 102: vowel(5.6, 10.5, 24.0, 0.80, 0.55, 0.0); break;
        case 103: vowel(2.2, 18.0, 28.0, 0.75, 0.60, 0.0); break;
        case 104: z.sum([](int h) { return (h % 3 == 0 ? 0.35 : 1.0) * std::pow(double(h), -0.42) * std::exp(-h / 24.0); }, 140); break;
        case 105: for (int h = 1; h <= 64; h++) z.s(h, ((h % 2 == 0 ? 0.8 : 0) + (h % 3 == 0 ? 0.65 : 0) + (h == 1 ? 1.0 : 0)) * std::pow(double(h), -0.85)); break;
        case 106: z.drawn([](double t) { double a = 1 - 2 * t, b = t < 0.31 ? 1 : -1; return a * b; }); break;
        case 107: z.drawn([](double t) { return t < 0.08 ? 1.0 : t < 0.5 ? -0.12 : t < 0.55 ? 0.75 : -0.12; }); break;
        case 108: for (int h = 1; h <= 160; h++) z.s(h, (h % 4 == 1 ? 1.0 : h % 4 == 2 ? 0.55 : 0.05) * std::pow(double(h), -0.75)); break;
        case 109: z.drawn([&](double t) { double x = 1.9 * std::sin(2 * pi * t) + 0.5 * std::sin(2 * pi * 15 * t) * (0.5 + 0.5 * std::cos(2 * pi * t)); return std::max(-1.0, std::min(1.25, x)); }); break;
        case 110: z.drawn([&](double t) { return std::tanh(2.6 * std::sin(2 * pi * t) + 1.3 * std::sin(4 * pi * t + 0.6)) + 0.18 * (1 - 2 * t); }); break;
        case 111: z.list({{1, 1}, {2, .42}, {3, .10}, {4, .06}, {7, .05}, {11, .03}}); break;
        default: z.s(1, 1); break;                                        // Drawn: each instance has its own
        }
    }

    Cycles() {
        for (int k = 0; k < NLEV; k++) {
            offset[k] = stride;
            int bits = 0;
            while ((1 << bits) < sizeOf(k)) bits++;
            shift[k] = 32 - bits;
            stride += sizeOf(k) + 3;
        }
        data.assign(size_t(kCycles) * stride, 0.0f);
        std::vector<double> re(4096), im(4096);
        std::unique_ptr<Spec> z(new Spec);
        for (int w = 0; w < kCycles; w++) {
            recipe(w, *z);
            double scale = 1;
            for (int k = 0; k < NLEV; k++) {
                int n = sizeOf(k), top = harmonics(k);
                for (int i = 0; i < n; i++) re[i] = im[i] = 0;
                for (int h = 1; h <= top && h < n / 2; h++) { re[h] = z->C[h]; im[h] = -z->S[h]; }
                fft(re.data(), im.data(), n, +1);
                if (k == 0) {
                    double sum = 0;
                    for (int i = 0; i < n; i++) sum += re[i] * re[i];
                    scale = kCycleRms / (std::sqrt(sum / n) + 1e-12);
                }
                float* t = data.data() + size_t(w) * stride + offset[k] + 1;
                for (int i = 0; i < n; i++) t[i] = float(re[i] * scale);
                t[-1] = t[n - 1]; t[n] = t[0]; t[n + 1] = t[1];
                if (k == RAWLEVEL) for (int i = 0; i < RAWN; i++) raw[w][i] = eight(t[i * (n / RAWN)]);
            }
        }
    }
    static float eight(float x) { return std::floor(x * 256.0f + 0.5f) * (1.0f / 256.0f); }     // 8 bits over the +-0.5 a wave uses
};
inline const Cycles& cycles() { static const Cycles c; return c; }

// The DRAWN wave of one instance: sixteen harmonics. Its tables are 512 points at every level; build() costs sixteen
// passes over 512 points and is called on the audio thread while a bar moves (at most once every few ticks).
struct Drawn {
    float now[16], to[16], sine[512];
    float table[8][515], raw[RAWN];
    static int slot(int level) { return level <= 10 ? 0 : level - 10; }       // Cycles' levels 10..17 hold 16, 11, 8, 5, 4, 3, 2, 1 harmonics
    const float* at(int level) const { return table[slot(level)] + 1; }
    Drawn() {
        for (int i = 0; i < 512; i++) sine[i] = std::sin(6.28318530717959f * i / 512.0f);
        for (int h = 0; h < 16; h++) { now[h] = 0; to[h] = h == 0 ? 1.0f : 0.0f; }
        std::memset(table, 0, sizeof table); std::memset(raw, 0, sizeof raw);
    }
    void set(int h, float x) { to[h] = x * x; }
    void jump() { for (int h = 0; h < 16; h++) now[h] = to[h]; build(); }
    bool step() {
        float d = 0;
        for (int h = 0; h < 16; h++) d = std::max(d, std::fabs(to[h] - now[h]));
        if (d == 0) return false;
        for (int h = 0; h < 16; h++) now[h] = d < 1e-4f ? to[h] : now[h] + 0.25f * (to[h] - now[h]);
        build();
        return true;
    }
    void build() {
        float sum = 0, acc[512];
        for (float a : now) sum += a * a;
        const float g = kCycleRms / std::sqrt(0.5f * sum + 1e-4f);
        for (float& a : acc) a = 0;
        for (int h = 1; h <= 16; h++) {
            const float a = now[h - 1] * g;
            for (int i = 0; i < 512; i++) acc[i] += a * sine[(i * h) & 511];
            for (int k = 0; k < 8; k++) {
                if (Cycles::harmonics(k + 10) != h) continue;
                float* t = table[k] + 1;
                std::memcpy(t, acc, sizeof acc);
                t[-1] = t[511]; t[512] = t[0]; t[513] = t[1];
            }
        }
        for (int i = 0; i < RAWN; i++) raw[i] = Cycles::eight(acc[i * 4]);
    }
};

// ---- the sample ROM ---------------------------------------------------------------------------------------------------
struct Zone { float root, top; uint32_t start, length, loop, half; };
struct Sound { uint32_t first, count, flags; };
struct SampleRom {
    static constexpr float kRate = 32000.0f;
    static constexpr uint32_t kGuard = 16;
    std::vector<Sound> sounds;
    std::vector<Zone> zones;
    std::vector<int16_t> data;
    bool ok = false;

    explicit SampleRom(const std::string& path) {
        std::FILE* f = std::fopen(path.c_str(), "rb");
        if (!f) return;
        char magic[4];
        uint32_t n[3] = {0, 0, 0};
        bool fine = std::fread(magic, 1, 4, f) == 4 && !std::memcmp(magic, "DGR1", 4) && std::fread(n, 4, 3, f) == 3 &&
                    n[0] == uint32_t(kPcm) && n[1] > 0 && n[1] < 20000 && n[2] > 0 && n[2] < 200000000u;
        if (fine) {
            sounds.resize(n[0]); zones.resize(n[1]); data.resize(n[2]);
            fine = std::fread(sounds.data(), sizeof(Sound), n[0], f) == n[0] && std::fread(zones.data(), sizeof(Zone), n[1], f) == n[1] &&
                   std::fread(data.data(), 2, n[2], f) == n[2];
        }
        std::fclose(f);
        for (size_t i = 0; fine && i < sounds.size(); i++)
            fine = sounds[i].count > 0 && sounds[i].first < n[1] && sounds[i].count <= n[1] - sounds[i].first;
        for (size_t i = 0; fine && i < zones.size(); i++) {
            const Zone& z = zones[i];
            fine = z.start > 0 && z.length > 8 && z.length < n[2] && z.start < n[2] - z.length && n[2] - z.length - z.start >= kGuard &&
                   (!z.loop || z.loop + 4 < z.length) && (!z.half || (z.half < n[2] - z.length / 2 && n[2] - z.length / 2 - z.half >= kGuard)) &&
                   z.root > -20 && z.root < 160;
        }
        ok = fine;
        if (!ok) { sounds.clear(); zones.clear(); data.clear(); }
    }
};
inline const SampleRom& samples() { static const SampleRom r(mpc::contentPath("digitz.rom")); return r; }
} // namespace dg
