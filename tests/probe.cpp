// Sound and behaviour checks for GreasyCratez Digitz. It runs the real plugin class, not a copy of its loop.
//
//   probe                 all checks (PASS / FAIL lines, exit code = failures);  --part N = only that part;  --parts = how many
//   probe --level I N     measures every Nth program from I (tools/level.py turns that into trims)
//   probe --wav DIR I N   renders demo phrases of every Nth program
#include "mpc_plugin.h"
#define GC_PLUGIN_ENTRY(x)
#include "../src/Digitz.cpp"

#include <chrono>
#include <complex>
#include <cstdio>
#include <fstream>
#include <functional>
#include <memory>
#include <string>
#include <vector>

using mpc::MidiEvent;
typedef std::vector<float> Buf;

struct Rig
{
    std::unique_ptr<Digitz> p{new Digitz()};
    int block = 128; double sr = 44100; bool host = false;        // host: through the SDK's own block call, as the MPC does (it resets after a load)
    std::vector<MidiEvent> q; long now = 0; Buf L, R;
    Rig() { p->prepare(sr, 512); }
    void prog(int i) { p->setProgram(i); p->reset(); }
    void put(int i, float v) { p->set(i, v); }
    void dry() { put(kfxmix, 0); }
    void send(MidiEvent e) { e.sampleOffset = 0; q.push_back(e); }
    void on(int n, int v = 100, int ch = 0) { send(MidiEvent::noteOn(ch, n, v)); }
    void off(int n, int ch = 0) { send(MidiEvent::noteOff(ch, n)); }
    void raw(int s, int a, int b) { MidiEvent e; e.size = 3; e.data[0] = (uint8_t)s; e.data[1] = (uint8_t)a; e.data[2] = (uint8_t)b; send(e); }
    void run(double sec) { runN((long)(sec * sr)); }
    void runN(long n)
    {
        while (n > 0)
        {
            const int k = (int)std::min<long>(n, block);
            const size_t at = L.size(); L.resize(at + k); R.resize(at + k);
            float* o[2] = {&L[at], &R[at]};
            mpc::ProcessContext c; c.outputs = o; c.numOutputs = 2; c.numFrames = k; c.sampleRate = sr;
            c.midi = q.data(); c.numMidiEvents = (int)q.size();
            c.transport.bpm = 120; c.transport.tempoValid = true;
            if (host) p->internalProcess(nullptr, o, k); else p->process(c);
            q.clear(); n -= k;
        }
    }
    void clear() { L.clear(); R.clear(); }
};

static double rms(const Buf& b, size_t a = 0, size_t e = (size_t)-1)
{ e = std::min(e, b.size()); double s = 0; for (size_t i = a; i < e; ++i) s += (double)b[i] * b[i]; return std::sqrt(s / std::max<size_t>(1, e - a)); }
static double peak(const Buf& b) { double m = 0; for (float x : b) m = std::max(m, (double)std::fabs(x)); return m; }
static double db(double x) { return 20 * std::log10(std::max(1e-9, x)); }
static bool finite(const Buf& b) { for (float x : b) if (!std::isfinite(x)) return false; return true; }

static std::vector<double> spectrum(const Buf& b, size_t at, size_t n = 32768)      // magnitudes, Blackman-Harris
{
    std::vector<std::complex<double>> a(n);
    for (size_t i = 0; i < n; ++i)
    {
        const double t = 2 * M_PI * i / n, w = 0.35875 - 0.48829 * cos(t) + 0.14128 * cos(2 * t) - 0.01168 * cos(3 * t);
        a[i] = (at + i < b.size() ? b[at + i] : 0) * w;
    }
    for (size_t i = 1, j = 0; i < n; ++i) { size_t bit = n >> 1; for (; j & bit; bit >>= 1) j ^= bit; j ^= bit; if (i < j) std::swap(a[i], a[j]); }
    for (size_t len = 2; len <= n; len <<= 1)
    {
        const std::complex<double> wl = std::polar(1.0, -2 * M_PI / len);
        for (size_t i = 0; i < n; i += len) { std::complex<double> w = 1; for (size_t k = 0; k < len / 2; ++k, w *= wl) { auto u = a[i + k], v = a[i + k + len / 2] * w; a[i + k] = u + v; a[i + k + len / 2] = u - v; } }
    }
    std::vector<double> m(n / 2); for (size_t i = 0; i < n / 2; ++i) m[i] = std::abs(a[i]); return m;
}
static double centroid(const Buf& b, size_t at, size_t n = 8192)
{ auto m = spectrum(b, at, n); double s = 0, t = 0; for (size_t i = 2; i < m.size(); ++i) { s += m[i] * i; t += m[i]; } return t > 0 ? s / t * 44100 / n : 0; }

static int fails = 0, only = 0;
static constexpr int kParts = 13;
static bool part(int n) { return only == 0 || only == n; }
template <class... A> static void check(bool ok, const char* f, A... a)
{ std::printf(ok ? "PASS " : "FAIL "); std::printf(f, a...); std::printf("\n"); if (!ok) ++fails; }

// Pitch by autocorrelation near an expected frequency (within 5 semitones); returns cents off, and how periodic it is.
static double cents(const Buf& b, size_t at, size_t n, double want, double* sure = nullptr)
{
    const double top = 44100 / want; const int lo = (int)(top / 1.34), hi = (int)(top * 1.34) + 2;
    std::vector<double> r(hi + 2); double best = -2; int k = lo;
    for (int d = std::max(2, lo - 1); d <= hi; ++d)
    { double s = 0, e = 1e-12, f = 1e-12; for (size_t i = at; i + d < std::min(b.size(), at + n); ++i) { s += (double)b[i] * b[i + d]; e += (double)b[i] * b[i]; f += (double)b[i + d] * b[i + d]; } r[d] = s / std::sqrt(e * f); if (d >= lo && d < hi && r[d] > best + 0.002) { best = r[d]; k = d; } }
    double p = k;
    if (k > lo && k < hi) { const double x = r[k - 1], y = r[k], z = r[k + 1]; if (std::fabs(x - 2 * y + z) > 1e-12) p += 0.5 * (x - z) / (x - 2 * y + z); }
    if (sure) *sure = best;
    return 1200 * std::log2(44100 / p / want);
}
// The same from the strongest of the first three partials: right for strings, whose higher partials are sharp.
static double partial(const Buf& b, size_t at, double want)
{
    const auto m = spectrum(b, at); double top = -1, best = 0; const double bin = 44100.0 / 32768;
    for (int h = 1; h <= 3; ++h) for (size_t i = (size_t)(h * want * 0.92 / bin); i <= (size_t)(h * want * 1.09 / bin) + 1; ++i)
        if (m[i] > top && i > 1) { top = m[i]; const double x = std::log(m[i - 1] + 1e-12), y = std::log(m[i] + 1e-12), z = std::log(m[i + 1] + 1e-12); best = 1200 * std::log2((i + 0.5 * (x - z) / (x - 2 * y + z)) * bin / (h * want)); }
    return best;
}
static double hz(int n) { return 440 * std::exp2((n - 69) / 12.0); }
static int cyclic(int c) { return c < kCycles1 ? c : c + kPcm1; }               // the wave number of cyclic wave c, of sample s
static int sampled(int s) { return s < kPcm1 ? s + kCycles1 : s + kCycles; }
static const char* waveName(int w) { return waveNames()[(size_t)w].c_str(); }
// one source, no movement, no effects, filters open
static void plain(Rig& r, int wave)
{
    r.dry(); r.put(ks1wave, (float)wave); r.put(ks1level, 100); r.put(ks1sus, 100); r.put(ks1brk, 100); r.put(kdrift, 0); r.put(kvel, 0); r.put(kvolume, -12);
    r.put(kf1cut, 18000); r.put(kf1env, 0); r.put(kf1key, 0); r.put(kspread, 0); r.put(kdetune, 0); r.put(kwvib, 0);
}
static double apart(const Rig& a, const Rig& b)
{ double s = 0; for (size_t i = 0; i < a.L.size(); ++i) s += std::pow(a.L[i] - b.L[i], 2) + std::pow(a.R[i] - b.R[i], 2); return db(std::sqrt(s / a.L.size()) / (rms(a.L) + rms(a.R) + 1e-9)); }

int main(int argc, char** argv)
{
    const std::string mode = argc > 1 ? argv[1] : "";
    const int programs = (int)(sizeof kPrograms / sizeof kPrograms[0]);
    if (mode == "--parts") { std::printf("%d\n", kParts); return 0; }
    if (mode == "--part") only = std::atoi(argv[2]);
    if (mode == "--level")
    {
        for (int i = std::atoi(argv[2]); i < programs; i += std::atoi(argv[3]))
        {
            auto play = [&](int vel, bool press) { Rig r; r.prog(i); r.run(0.05); r.clear(); for (int n : {48, 55, 60, 64}) r.on(n, vel); if (press) { r.raw(0xD0, 127, 0); r.raw(0xB0, 1, 127); } r.run(2.2); for (int n : {48, 55, 60, 64}) r.off(n); r.run(0.5); return r; };
            Rig a = play(100, false), b = play(127, true);
            double loud = 0; for (size_t t = 0; t + 17640 < a.L.size(); t += 4410) loud = std::max(loud, std::sqrt(0.5 * (std::pow(rms(a.L, t, t + 17640), 2) + std::pow(rms(a.R, t, t + 17640), 2))));
            std::printf("%s\t%.2f\t%.3f\t%.3f\t%.0f\t%.1f\n", kPrograms[i].name, db(loud), std::max(peak(a.L), peak(a.R)), std::max(peak(b.L), peak(b.R)), centroid(a.L, 4410), db(rms(a.L)) - db(rms(a.R)));
        }
        return 0;
    }
    if (mode == "--wav")
    {
        for (int i = std::atoi(argv[3]); i < programs; i += std::atoi(argv[4]))
        {
            Rig r; r.prog(i); r.run(0.05); r.clear();
            const int riff[8] = {36, 48, 55, 60, 63, 67, 72, 60};
            for (int n : riff) { r.on(n, 70 + 7 * (n % 8)); r.run(0.32); r.off(n); r.run(0.05); }
            for (int n : {48, 55, 60, 63, 67}) r.on(n, 100); r.run(1.8); for (int n : {48, 55, 60, 63, 67}) r.off(n); r.run(1.2);
            char name[300]; std::snprintf(name, sizeof name, "%s/%03d %s.wav", argv[2], i + 1, kPrograms[i].name);
            std::ofstream f(name, std::ios::binary); const uint32_t n = (uint32_t)r.L.size() * 4;
            auto u4 = [&](uint32_t x) { f.write((char*)&x, 4); }; auto u2 = [&](uint16_t x) { f.write((char*)&x, 2); };
            f << "RIFF"; u4(36 + n); f << "WAVEfmt "; u4(16); u2(1); u2(2); u4(44100); u4(176400); u2(4); u2(16); f << "data"; u4(n);
            for (size_t k = 0; k < r.L.size(); ++k) { u2((uint16_t)(int16_t)(std::max(-1.f, std::min(1.f, r.L[k])) * 32767)); u2((uint16_t)(int16_t)(std::max(-1.f, std::min(1.f, r.R[k])) * 32767)); }
        }
        return 0;
    }
    if (mode == "--waves")        // the shapes for the skin's pictures
    {
        std::ofstream f(argv[2]); f << "[";
        for (int w = 0; w < kWaves; ++w)
        {
            f << (w ? ",\n[" : "[");
            if (cycleOf(w) >= 0) for (int i = 0; i <= 128; ++i) f << (i ? "," : "") << cycles().at(w == kDrawn ? 0 : cycleOf(w), 5)[(i & 127) * (Cycles::sizeOf(5) / 128)];
            else
            {
                const Sound& s = samples().sounds[(size_t)pcmOf(w)]; const Zone& z = samples().zones[s.first + s.count / 2]; const int n = (int)std::min<uint32_t>(z.length, isLoop(w) ? 64000 : 32000);
                for (int i = 0; i < 56; ++i) { double e = 0; for (int k = n * i / 56; k < n * (i + 1) / 56; ++k) e = std::max(e, std::fabs(samples().data[z.start + k] / 32768.0)); f << (i ? "," : "") << e; }
            }
            f << "]";
        }
        f << "]\n"; return 0;
    }
    if (part(1))        // cyclic waves: in tune, equally loud, nothing folded back
    {
        double worst = 0, lo = 99, hi = -99, dirt = -200; int at = 0, da = 0;
        for (int cy = 0; cy < kCycles; ++cy)
        {
            const int w = cyclic(cy); Rig r; plain(r, w); r.on(57); r.run(0.9);
            const double c = std::fabs(cents(r.L, 8820, 16000, 220)), l = db(rms(r.L, 8820));
            if (c > worst) { worst = c; at = w; } lo = std::min(lo, l); hi = std::max(hi, l);
            Rig q; plain(q, w); q.on(91); q.run(1.0); auto m = spectrum(q.L, 8820);        // everything away from a harmonic is dirt
            const double step = hz(91) * 32768 / 44100; double good = 0, bad = 0;
            for (size_t i = 8; i < m.size(); ++i) { const double h = i / step, d = std::fabs(h - std::floor(h + 0.5)) * step; (d < 6 ? good : bad) += m[i] * m[i]; }
            const double x = 10 * std::log10(bad / good); if (x > dirt) { dirt = x; da = w; }
        }
        check(worst < 1.0, "112 waves in tune: worst %.2f cents (%s)", worst, waveName(at));
        check(hi - lo < 6, "112 waves equally loud: %.1f to %.1f dB", lo, hi);
        check(dirt < -60, "nothing folds back at G6: worst %.0f dB (%s)", dirt, waveName(da));
    }
    if (part(2) || part(3))        // samples: every tonal sound in tune over its keys, and no break in the loops
    {
        check(samples().ok, "the sample ROM loads: %.0f zones", (double)samples().zones.size());
        int off = 0, tried = 0, clicks = 0, quiet = 0;
        for (int sm = 0; sm < kPcm; ++sm)
        {
            const int w = sampled(sm); if (isKit(w) || isLoop(w) || (sm & 1) != (only == 3)) continue;
            const Sound& s = samples().sounds[(size_t)sm];
            const bool noise = std::string(waveName(w)) == "Steam" || std::string(waveName(w)) == "Scrape" || std::string(waveName(w)) == "Shimmer" || std::string(waveName(w)).find("Noise") != std::string::npos || std::string(waveName(w)) == "Breath" || std::string(waveName(w)) == "Tick" || std::string(waveName(w)) == "Clank" || std::string(waveName(w)) == "Whispers";
            const int from = std::max(24, (int)samples().zones[s.first].root), to = std::min(100, (int)samples().zones[s.first + s.count - 1].root);
            for (int n = from; n <= std::max(from, to); n += 5)
            {
                Rig r; plain(r, w); r.on(n); r.run(3.2);
                if (rms(r.L, 0, 50000) < 0.003) { ++quiet; std::printf("   %s key %d is silent\n", waveName(w), n); }
                const Zone* z = &samples().zones[s.first]; for (uint32_t i = 0; i + 1 < s.count && n > z->top; ++i) ++z;
                if (!noise && z->loop && s.count > 1)
                {
                    double c = partial(r.L, 100000, hz(n)); const double c2 = cents(r.L, 100000, 12000, hz(n)); ++tried; if (std::fabs(c2) < std::fabs(c)) c = c2;      // off only when both readings say so: choirs and rotors waver
                    const bool loose = z->length - z->loop > 25000 || std::string(waveName(w)) == "Tack Grand";      // sections, rotors and a badly tuned piano waver by design
                    if (std::fabs(c) > (loose ? 26 : 12)) { ++off; std::printf("   %-14s key %3d: %+.0f cents\n", waveName(w), n, c); }
                }
            }
        }
        check(off == 0, "samples in tune: %.0f of %.0f notes off", (double)off, (double)tried);
        for (const Zone& z : samples().zones) if (z.loop > 2)          // the sharpest corner at the seam against the sharpest inside the loop
        {
            const int16_t* d = samples().data.data() + z.start; auto bend = [&](uint32_t i) { return std::abs(d[i] - 2 * d[i + 1] + d[i + 2]); }; int in = 0, seam = 0;
            for (uint32_t i = z.loop; i + 4 < z.length; ++i) in = std::max(in, bend(i)); for (uint32_t i = z.length - 3; i <= z.length; ++i) seam = std::max(seam, bend(i));
            if (seam > 1.1 * in + 2) ++clicks;
        }
        check(clicks == 0, "loops run on without a step: %.0f with one", (double)clicks);
        check(quiet == 0, "every sound sounds: %.0f silent keys", (double)quiet);
    }
    if (part(4))        // envelopes, layers, machines
    {
        { Rig r; plain(r, 0); r.put(ks1delay, 500); r.on(60); r.run(1); check(rms(r.L, 0, 21000) < 1e-5 && rms(r.L, 23000) > 0.02, "a delay of 0.5 s: %.4f before, %.3f after", rms(r.L, 0, 21000), rms(r.L, 23000)); }
        {
            Rig r; plain(r, 0); r.put(ks1atk, 200); r.put(ks1dec, 300); r.put(ks1brk, 50); r.put(ks1slp, 500); r.put(ks1sus, 80); r.put(ks1rel, 300); r.on(69); r.run(1.5); r.off(69); r.run(0.6);
            Rig f; plain(f, 0); f.on(69); f.run(1); const double top = rms(f.L, 22050);          // the same note, held at full
            auto l = [&](double t) { const size_t a = (size_t)(t * 44100); return rms(r.L, a - 200, a + 200) / top; };
            check(l(0.1) > 0.5 && l(0.1) < 0.75 && l(0.197) > 0.95 && std::fabs(l(0.496) - 0.25) < 0.03 && std::fabs(l(1.2) - 0.64) < 0.02 && l(1.85) < 1e-3, "attack %.2f, break %.2f, sustain %.2f, released %.5f of full", l(0.1), l(0.496), l(1.2), l(1.85));
        }
        auto level = [](int note, int vel, std::function<void(Rig&)> set) { Rig r; plain(r, 0); set(r); r.on(note, vel); r.run(0.3); return rms(r.L, 4000); };
        for (int k : {4, 5, 6, 7}) { const double a = level(60, 40, [&](Rig& r) { r.put(ks1curve, (float)k); }), b = level(60, 120, [&](Rig& r) { r.put(ks1curve, (float)k); }); check((k & 1) ? a > 10 * b : b > 10 * a, "velocity curve %d: soft %.4f, hard %.4f", k, a, b); }
        for (int k : {1, 2, 3, 4}) { const double a = level(40, 100, [&](Rig& r) { r.put(ks1zone, (float)k); }), b = level(80, 100, [&](Rig& r) { r.put(ks1zone, (float)k); }); check((k & 1) ? a > 10 * b : b > 10 * a, "key zone %d: low %.4f, high %.4f", k, a, b); }
        auto play = [](std::function<void(Rig&)> set) { Rig r; plain(r, 2); r.put(ks2wave, 3); r.put(ks2level, 60); r.put(ks2semi, 7); r.put(ks3wave, 2); r.put(ks3level, 60); r.put(ks4wave, 2); r.put(ks4level, 60); r.put(ks4semi, 5); r.put(kf1cut, 900); r.put(kf2cut, 2500); r.put(kf1env, 20); set(r); r.raw(0xD0, 90, 0); r.raw(0xB0, 1, 90); r.on(45, 60); r.on(57, 100); r.run(1.6); r.off(45); r.run(0.6); return r; };
        const Rig a = play([](Rig&) {}); int dead = 0, wild = 0;
        for (int i = 1; i < kSound; ++i)
        {
            const mpc::Param& d = a.p->param(i); double most = -200;
            auto help = [&](Rig& r)                                  // what a control needs before it can be heard
            {
                if (i == kf1res || i == kf2res) r.put(kmachine, 2);
                if (i >= kh1 && i <= kh16) r.put(ks1wave, kDrawn);
                if ((i >= kvrate && i <= kvdelay) || (i - ks1vib) % kPerSource == 0) { r.put(kvdepth, 50); r.put(kvdelay, 200); }
                if (i >= klrate && i <= klfade) r.put(klf1, 60);
                if ((i >= kbtime && i <= kbvel) || (i - ks1abend) % kPerSource == 0) { r.put(kbstart, 12); r.put(kbend2, -5); r.put(kbtime, 300); }
                if (i >= kf1atk && i <= kf2tim) { for (int k = 0; k < 4; ++k) r.put(ks1rel + k * kPerSource, 2000); r.put(ks3sus, 60); r.put(kf2cut, 700); r.put(kf1sus, 80); r.put(kf2sus, 80); r.put(kf1env, 60); r.put(kf2env, 60); }
                if (i >= kx1type && i <= kwidth) { r.put(kfxmix, 100); r.put(kx1mix, 60); r.put(kx2mix, 60); r.put(kspread, 60); }
                if (i == kfxmix) r.put(kfxmix, 100);
                if (i >= ks1atk && i <= ks4rel) for (int k = 0; k < 4; ++k) { r.put(ks1brk + k * kPerSource, 30); r.put(ks1sus + k * kPerSource, 70); }
                if (i == ksplit) r.put(ks1zone, 1);
                if (i == kswitch) r.put(ks1curve, 4);
                if (i == kvel) r.put(kvel, 60);
                if (i == kvatk) r.put(ks1atk, 60);
                if (i == kglide) r.put(kvoices, 0);
                if (i > kchase && i <= kccount) r.put(kchase, 1);
                if (i == kbend) r.raw(0xE0, 0, 100);
            };
            for (float v : {d.min, d.max, 0.5f * (d.min + d.max)})
            {
                Rig b = play([&](Rig& r) { help(r); r.put(i, v); }), c = play(help);
                most = std::max(most, apart(b, c)); if (!finite(b.L) || peak(b.L) > 1.0) { ++wild; std::printf("   %s at %g: peak %.2f\n", d.name.c_str(), v, peak(b.L)); }
            }
            if (most < -50) { ++dead; std::printf("   %s does nothing (%.0f dB)\n", d.name.c_str(), most); }
        }
        check(dead == 0 && wild == 0, "every control does something: %.0f dead, %.0f too loud", (double)dead, (double)wild);
    }
    if (part(5))        // filters
    {
        auto tone = [](int machine, float cut, float res, int route, double f) { Rig r; plain(r, 0); r.put(kmachine, (float)machine); r.put(kroute, (float)route); r.put(kf1cut, cut); r.put(kf2cut, cut); r.put(kf2env, 0); r.put(kf2key, 0); r.put(kf1res, res); r.put(kf2res, res); r.on((int)std::lround(69 + 12 * std::log2(f / 440))); r.run(0.6); auto s = spectrum(r.L, 8820, 8192); double top = 0; for (size_t i = (size_t)(f * 8192 / 44100) - 3; i <= (size_t)(f * 8192 / 44100) + 4; ++i) top = std::max(top, s[i]); return db(top); };      // that tone alone: Raw Hybrid adds grit of its own
        for (int m : {1, 2, 3, 4, 5}) { const double a = tone(m, 500, 0, 2, 2093), b = tone(m, 500, 0, 2, 4186), c = tone(m, 500, 0, 1, 2093), e = tone(m, 500, 0, 1, 4186); const double want = m == 1 || m == 5 ? 24 : 12; check(std::fabs(a - b - want) < 3.5 && std::fabs(c - e - 2 * want) < 7, "machine %d falls %.0f dB an octave, %.0f in series", m, a - b, c - e); }
        const double flat = tone(2, 1000, 0, 2, 1000), res = tone(2, 1000, 100, 2, 1000); check(res - flat > 18 && res - flat < 40, "16 Bit resonance lifts the edge by %.0f dB", res - flat);
        { Rig r; plain(r, 2); r.put(kmachine, 1); r.put(kf1cut, 1000); r.put(kf1res, 100); r.put(ks1level, 6); r.on(24); r.run(2); auto m = spectrum(r.L, 30000); size_t k = 30; for (size_t i = 30; i < m.size(); ++i) if (m[i] > m[k]) k = i; const double f = k * 44100.0 / 32768; check(f > 930 && f < 1070, "Hybrid whistles at its cutoff: %.0f Hz", f); }
    }
    if (part(6))        // effects: every type is heard, stays bounded, dies away, and does not lean
    {
        for (int t = 1; t < 16; ++t)
        {
            auto play = [&](float mix, float time, float depth) { Rig r; plain(r, 2); r.put(kfxmix, 100); r.put(kx2mix, 0); r.put(kx1type, (float)t); r.put(kx1mix, mix); r.put(kx1time, time); r.put(kx1depth, depth); r.put(kf1cut, 3000); for (int n : {48, 55, 51, 58, 62, 53, 60, 46}) { r.on(n); r.on(n + 7); r.run(0.25); r.off(n); r.off(n + 7); } r.run(12); return r; };
            const Rig a = play(0, 50, 50), b = play(100, 50, 60); const double x = apart(b, a), lean = db(rms(b.L, 0, 90000)) - db(rms(b.R, 0, 90000)), loud = db(rms(b.L, 4000, 50000)) - db(rms(a.L, 4000, 50000)), tail = rms(b.L, b.L.size() - 4410);
            const Rig c = play(100, 100, 100), d = play(100, 0, 100);
            const bool ok = x > -30 && std::fabs(lean) < 1.6 && loud > -8 && loud < 7 && (tail < 1e-4) && finite(c.L) && peak(c.L) < 1 && peak(d.L) < 1;
            check(ok, "%-10s differs %.0f dB, lean %.1f dB, level %+.1f dB, tail %.6f, peaks %.2f %.2f", a.p->param(kx1type).choices[(size_t)t].c_str(), x, lean, loud, tail, peak(c.L), peak(d.L));
        }
        Rig r; plain(r, 0); r.put(kfxmix, 100); r.put(kx1mix, 100); r.on(48); r.run(0.5); double step = 0;
        for (int t = 0; t < 32; ++t) { r.put(kx1type, (float)(t * 7 % 16)); r.clear(); r.run(0.35); for (size_t i = 2; i < r.L.size(); ++i) step = std::max(step, (double)std::fabs(r.L[i] - 2 * r.L[i - 1] + r.L[i - 2])); }
        check(step < 0.06, "changing the type while a note sounds: largest kink %.4f", step);
    }
    if (part(7) || part(8))        // every program
    {
        int bad = 0; double lo = 99, hi = -99;
        for (int i = only == 8 ? 1 : 0; i < programs; i += only ? 2 : 1)
        {
            Rig r; r.prog(i); r.run(0.05); r.clear(); for (int n : {48, 55, 60, 64}) r.on(n); r.run(2.5); const double l = db(rms(r.L, 0, 60000)), b = l - db(rms(r.R, 0, 60000)), pk = std::max(peak(r.L), peak(r.R));
            for (int n : {48, 55, 60, 64}) r.off(n); r.clear(); r.run(25); const double end = rms(r.L, r.L.size() - 4410);
            const bool ok = finite(r.L) && l > -45 && pk < 1 && std::fabs(b) < 3 && end < 1e-3; lo = std::min(lo, l); hi = std::max(hi, l);
            if (!ok) { ++bad; std::printf("   %-22s level %.1f peak %.2f lean %.1f end %.6f\n", kPrograms[i].name, l, pk, b, end); }
        }
        check(bad == 0, "programs sound, stay under full scale, sit in the middle and end: %.0f do not (%.0f to %.0f dB)", (double)bad, lo, hi);
    }
    if (part(9))        // block size, silence, retrigger, mono, display, state, lost ROM
    {
        auto play = [](int block, int prog) { Rig r; r.block = block; r.prog(prog); r.on(48); r.on(55); r.runN(22016); r.off(48); r.runN(22016); return r; };
        for (int g : {0, programs / 3, programs / 2, programs - 1}) { Rig a = play(128, g), b = play(32, g), c = play(512, g); const double d = std::max(apart(a, b), apart(a, c)); check(d < -90, "%s: same sound at 32, 128 and 512 frames (%.0f dB)", kPrograms[g].name, d); }
        { Rig q; q.run(4); q.clear(); q.run(0.2); check(peak(q.L) == 0, "silent when nothing plays: %g", peak(q.L)); }
        { Rig r; plain(r, 0); r.on(60); r.run(0.5); double kink = 0; for (int k = 0; k < 40; ++k) { r.clear(); r.on(60, 40 + 2 * k); r.run(0.043); for (size_t i = 2; i < r.L.size(); ++i) kink = std::max(kink, (double)std::fabs(r.L[i] - 2 * r.L[i - 1] + r.L[i - 2])); } check(kink < 0.02, "the same key again and again: largest kink %.4f", kink); }
        for (int v : {0, 1}) { Rig r; plain(r, 0); r.put(kvoices, (float)v); r.on(48); r.run(0.3); r.on(60); r.run(0.3); r.off(60); r.run(0.4); const double back = cents(r.L, r.L.size() - 9000, 8000, hz(48)); r.off(48); r.run(0.6); check(std::fabs(back) < 5 && rms(r.L, r.L.size() - 2000) < 1e-4, "%s: back to the held key (%.1f cents), then silence", v ? "Legato" : "Mono", back); }
        { Rig r; plain(r, 0); r.raw(0xB0, 64, 127); r.on(60); r.run(0.2); r.off(60); r.run(0.5); const double h = rms(r.L, r.L.size() - 4000); r.raw(0xB0, 64, 0); r.run(0.6); check(h > 0.02 && rms(r.L, r.L.size() - 2000) < 1e-4, "the pedal holds (%.3f) and lets go", h); }
        { Rig r; plain(r, 0); r.on(60); r.run(0.5); r.raw(0xE0, 127, 127); r.run(0.5); check(std::fabs(cents(r.L, 30000, 12000, hz(62))) < 3, "the bender reaches 2 semitones: %.1f cents off", cents(r.L, 30000, 12000, hz(62))); }
        { Rig r; r.prog(3 % programs); const auto s = r.p->internalSaveState(); Rig q; q.p->internalLoadState(s.data(), s.size()); int d = 0; for (int i = 0; i < kSound; ++i) d += q.p->get(i) != r.p->get(i); check(d == 0, "a project keeps every setting: %.0f differ", (double)d); }
        for (const char* path : {"no such file", "plugin.json", "Content/CREDITS.txt"}) check(!SampleRom(path).ok, "a wrong sample ROM is refused: %s", path);
        {   // a cut-off ROM
            std::ifstream f("Content/digitz.rom", std::ios::binary); std::vector<char> b(1000000); f.read(b.data(), (long)b.size()); { std::ofstream o("build/cut.rom", std::ios::binary); o.write(b.data(), (long)b.size()); } check(!SampleRom("build/cut.rom").ok, "a cut-off sample ROM is refused%s", "");
        }
        { Rig r; plain(r, kKits); int n = 0; for (int k = 0; k < 128; ++k) { r.clear(); r.on(k); r.run(0.12); n += rms(r.L) > 1e-4; } check(n == 128, "a kit answers on every key: %.0f of 128", (double)n); }
        { Rig r; plain(r, kLoops); r.put(ks1zone, 5); r.on(80); r.run(4.4); double best = 0; int at = 0; for (int d = 60000; d < 110000; d += 5) { double s = 0; for (int i = 20000; i < 70000; i += 3) s += r.L[i] * r.L[i + d]; if (s > best) { best = s; at = d; } } check(std::abs(at - 88200) < 30, "a rhythm loop repeats after one bar: %.3f s", at / 44100.0); }
    }
    if (part(10) || part(11))        // anything goes
    {
        Rng g; g.s = only == 11 ? 77 : 1234567; int wild = 0;
        for (double sr : {44100.0, 48000.0, 96000.0})
        {
            Rig r; r.sr = sr; r.p->prepare(sr, 512);
            for (int n = 0; n < 500; ++n)
            {
                if (n % 10 == 0) for (int i = 0; i < kSound; ++i) { const mpc::Param& d = r.p->param(i); r.put(i, d.min + g.next() * (d.max - d.min)); }
                const int i = (int)(g.next() * kSound); const mpc::Param& d = r.p->param(i); const float x = g.next(); r.put(i, x < 0.2f ? d.min : x > 0.8f ? d.max : d.min + g.next() * (d.max - d.min));
                if (g.next() < 0.7f) r.on((int)(g.next() * 128), 1 + (int)(g.next() * 126)); else r.off((int)(g.next() * 128));
                if (g.next() < 0.1f) r.raw(0xD0, (int)(g.next() * 127), 0); if (g.next() < 0.1f) r.raw(0xE0, 0, (int)(g.next() * 127)); if (g.next() < 0.05f) r.raw(0xB0, 64, g.next() < 0.5f ? 127 : 0);
                r.block = 1 + (int)(g.next() * 511); r.clear(); r.runN((long)(sr * 0.03)); if (!finite(r.L) || !finite(r.R) || peak(r.L) > 1.0001 || peak(r.R) > 1.0001) ++wild;
            }
        }
        check(wild == 0, "random settings, notes and block sizes at 44.1, 48 and 96 kHz: %.0f bad blocks", (double)wild);
    }
    if (part(12))        // sync, pulse width, balance, chase, the two later machines, a project saved with 0.1.0
    {
        auto two = [](Rig& r) { plain(r, 2); r.put(ks1level, 0); r.put(ks2wave, 2); r.put(ks2level, 100); r.put(ks2sus, 100); r.put(ks2brk, 100); };
        auto dirt = [](const Buf& b, int note) { auto m = spectrum(b, 8820); const double step = hz(note) * 32768 / 44100; double good = 0, bad = 0; for (size_t i = 8; i < m.size(); ++i) { const double h = i / step, d = std::fabs(h - std::floor(h + 0.5)) * step; (d < 6 ? good : bad) += m[i] * m[i]; } return 10 * std::log10(bad / good); };
        for (int note : {45, 57, 72}) for (int up : {7, 22}) { Rig r; two(r); r.put(ksync12, 1); r.put(ks2semi, (float)up); r.on(note); r.run(1.0); const double c = cents(r.L, 8820, 16000, hz(note)), x = dirt(r.L, note); check(std::fabs(c) < 2 && x < -36 && peak(r.L) < 1, "sync: key %d, second source +%d keeps the first one's pitch (%.1f cents), dirt %.0f dB", note, up, c, x); }
        { Rig r; two(r); r.put(ks2wave, 0); r.put(ksync12, 1); r.put(ksweep2, 24); r.put(kf1atk, 1); r.put(kf1dec, 800); r.put(kf1brk, 10); r.put(kf1sus, 0); r.on(45); r.run(1.2); const double a = centroid(r.L, 1500), b = centroid(r.L, 40000); check(a > 1.25 * b, "the sweep opens the synced wave: %.0f Hz falling to %.0f Hz", a, b); }
        for (int wv : {3, 2, 9}) for (int w : {5, 50, 100}) { Rig a, b; plain(a, wv); plain(b, wv); b.put(kwidth12, (float)w); a.on(57); b.on(57); a.run(1.0); b.run(1.0); const double l = db(rms(b.L, 8820)) - db(rms(a.L, 8820)); check(std::fabs(cents(b.L, 8820, 16000, 220)) < 1 && l > -9 && l < 3.5 && peak(b.L) < 1 && dirt(b.L, 57) < -60, "%s, width %d: in tune, %+.1f dB, dirt %.0f dB", waveName(wv), w, l, dirt(b.L, 57)); }
        { Rig a, b; plain(a, 3); plain(b, 3); b.put(kwidth34, 1); b.put(kwidth12, 0.02f); a.on(57); b.on(57); a.run(0.5); b.run(0.5); check(apart(b, a) < -40, "a square of width 0 is the square: %.0f dB apart", apart(b, a)); }
        {   // pairs an octave and a half apart
            auto lay = [](Rig& r) { plain(r, 0); r.put(ks3wave, 0); r.put(ks3level, 100); r.put(ks3semi, 19); r.put(ks3sus, 100); r.put(ks3brk, 100); r.put(kf2cut, 18000); r.put(kf2env, 0); };
            auto part2 = [](const Buf& b, size_t at) { auto m = spectrum(b, at, 4096); double lo = 0, hi = 0; for (size_t i = 5; i < 100; ++i) (i < 45 ? lo : hi) = std::max(i < 45 ? lo : hi, m[i]); return db(lo) - db(hi); };
            Rig a, b, m; lay(a); lay(b); lay(m); a.put(kbalpair, -100); b.put(kbalpair, 100); a.on(60); b.on(60); m.on(60); a.run(0.5); b.run(0.5); m.run(0.5);
            check(part2(a.L, 8000) > 50 && part2(b.L, 8000) < -50 && std::fabs(part2(m.L, 8000)) < 3, "balance: %.0f dB, even %.0f dB, %.0f dB", part2(a.L, 8000), part2(m.L, 8000), part2(b.L, 8000));
            for (int mode : {1, 2, 3})
            {
                Rig r; lay(r); r.put(kchase, (float)mode); r.put(kccount, 4); r.put(kclevel, 80); r.put(kvel, 100); r.put(ks1rel, 20); r.put(ks3rel, 20); r.on(60, 120); r.run(0.1); r.off(60); r.run(3.4);
                std::string who; std::vector<double> l; for (int k = 0; k < 6; ++k) { const size_t at = (size_t)((0.25 * k + 0.02) * 44100); const double e = rms(r.L, at, at + 3000), q = part2(r.L, at); l.push_back(e); who += e < 1e-4 ? '-' : q > 20 ? 'A' : q < -20 ? 'B' : 'S'; }
                const char* want[4] = {"", "SSSSS-", "ABABA-", "ABBBB-"};
                check(who == want[mode] && l[4] < 0.8 * l[2] && rms(r.L, r.L.size() - 4000) < 1e-5, "chase %s: %s, fading %.3f %.3f, then silent", r.p->param(kchase).choices[(size_t)mode].c_str(), who.c_str(), l[2], l[4]);
            }
            Rig q; lay(q); q.put(kchase, 1); q.put(kccount, 8); q.on(60); q.run(0.4); q.raw(0xB0, 123, 0); q.run(1.5); check(rms(q.L, q.L.size() - 30000) < 1e-5, "all notes off also stops the repeats: %g", rms(q.L, q.L.size() - 30000));
        }
        auto cut = [](int machine, int wave, float hzc) { Rig r; plain(r, wave); r.put(kmachine, (float)machine); r.put(kf1cut, hzc); r.on(60); r.run(0.5); return centroid(r.L, 4000); };
        const int horn = 96 + 31; check(cut(4, 2, 200) < 0.4 * cut(4, 2, 18000) && std::fabs(cut(4, horn, 200) / cut(4, horn, 18000) - 1) < 0.01 && cut(3, horn, 200) < 0.8 * cut(3, horn, 18000), "Partials filters the saw (%.0f of %.0f Hz) and lets %s pass (%.0f of %.0f)", cut(4, 2, 200), cut(4, 2, 18000), waveName(horn), cut(4, horn, 200), cut(4, horn, 18000));
        { auto ring = [](int m) { Rig r; plain(r, 2); r.put(kmachine, (float)m); r.put(kf1cut, 1000); r.put(kf1res, 100); r.put(ks1level, 4); r.on(24); r.run(2); auto s = spectrum(r.L, 30000); double top = 0; for (size_t i = 690; i < 800; ++i) top = std::max(top, s[i]); return db(top); }; const double h = ring(mHybrid), w = ring(mRaw); check(w < h - 6, "Raw Hybrid rings %.0f dB under Hybrid's whistle", h - w); }
        {
            Rig r; std::vector<uint8_t> s; auto u4 = [&](uint32_t v) { for (int i = 0; i < 4; ++i) s.push_back((uint8_t)(v >> (8 * i))); }; auto f4 = [&](float f) { uint32_t v; std::memcpy(&v, &f, 4); u4(v); };
            for (char c : {'M', 'P', 'C', 'P'}) s.push_back((uint8_t)c); u4(2); u4(6);
            struct Old { const char* id; float v, norm; }; for (const Old& o : {Old{"volume", -9, 31.0f / 46}, Old{"machine", 3, 1}, Old{"s1wave", 96, 96 / 182.0f}, Old{"s2wave", 182, 1}, Old{"s3wave", 95, 95 / 182.0f}, Old{"s2level", 40, 0.4f}}) { s.push_back((uint8_t)std::strlen(o.id)); for (const char* c = o.id; *c; ++c) s.push_back((uint8_t)*c); f4(o.v); f4(o.norm); } u4(0);
            r.p->internalLoadState(s.data(), s.size()); check(r.p->get(kmachine) == 3 && r.p->get(ks1wave) == 96 && r.p->get(ks2wave) == 182 && r.p->get(ks3wave) == 95 && r.p->get(kchase) == 0 && r.p->get(ksync12) == 0, "a project from 0.1.0 opens with its own waves: %s, %s, %s", waveName((int)r.p->get(ks1wave)), waveName((int)r.p->get(ks2wave)), waveName((int)r.p->get(ks3wave)));
        }
    }
    if (part(kParts))        // cost, alone
    {
        { const auto t = std::chrono::steady_clock::now(); { Cycles c; (void)c; } const auto u = std::chrono::steady_clock::now(); { SampleRom r(mpc::contentPath("digitz.rom")); (void)r; }
          std::printf("   first load: waves %.0f ms, sample ROM %.0f ms, %.1f MB held\n", std::chrono::duration<double>(u - t).count() * 1000, std::chrono::duration<double>(std::chrono::steady_clock::now() - u).count() * 1000, (cycles().data.size() * 4.0 + samples().data.size() * 2.0) / 1e6); }
        auto cost = [](const char* n, std::function<void(Rig&)> set, int notes)
        {
            Rig r; set(r); for (int i = 0; i < notes; ++i) r.on(30 + 4 * i); r.run(0.3); r.clear();
            const auto t = std::chrono::steady_clock::now(); r.run(6.0);
            std::printf("   %-34s %.2f %% of one PC core\n", n, 100 * std::chrono::duration<double>(std::chrono::steady_clock::now() - t).count() / 6.0);
        };
        auto full = [](Rig& r, int m) { for (int k = 0; k < 4; ++k) { const int b = ks1wave + k * kPerSource; r.put(b, k & 1 ? (float)(kCycles1 + 30) : 2.0f); r.put(b + 1, 70); r.put(b + 10, 80); r.put(b + 12, 80); } r.put(kmachine, (float)m); r.put(kvoices, 6); };
        cost("one source, 8 notes, two effects", [](Rig& r) { r.put(ks1sus, 80); r.put(ks1brk, 80); }, 8);
        cost("four sources, 8 notes, two effects", [&](Rig& r) { full(r, 3); }, 8);
        cost("four sources, 16 notes, no effects", [&](Rig& r) { full(r, 3); r.dry(); r.put(kx1type, 0); r.put(kx2type, 0); }, 16);
        for (int m = 0; m < 6; ++m) { const char* n[] = {"16 notes, two effects, 8 Bit", "16 notes, two effects, Hybrid", "16 notes, two effects, 16 Bit", "16 notes, two effects, Station", "16 notes, two effects, Partials", "16 notes, two effects, Raw Hybrid"}; cost(n[m], [&](Rig& r) { full(r, m); }, 16); }
        cost("16 notes, Hybrid, sync and width", [&](Rig& r) { full(r, 1); for (int k = 0; k < 4; ++k) r.put(ks1wave + k * kPerSource, 3); r.put(ksync12, 1); r.put(ksync34, 1); r.put(kwidth12, 40); r.put(kwidth34, 40); r.put(klwidth, 40); }, 16);
        cost("nothing playing", [](Rig&) {}, 0);
    }
    return fails;
}
