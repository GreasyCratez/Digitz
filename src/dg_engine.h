// Digitz's voices. Everything runs in ticks of 32 samples: envelopes, pitch and filter settings are worked out once a tick
// and drawn as straight lines inside it.
//
//   four sources (cyclic wave, drawn wave or sample; own envelope, delay, velocity curve, key zone)
//     -> hard sync and pulse width (cyclic waves) -> ring modulation inside the pairs 1-2 and 3-4 -> level and pan -> Grain -> drive
//     -> two stereo filters, side by side or in series -> tremolo and pan
//   On the PARTIALS machine samples go round the filters. CHASE plays a note again in time, the pairs taking turns if asked.
//
// Original code (MIT). No allocation, no locks; the tables and the ROM are read-only and shared.
#pragma once
#include "dg_waves.h"
#include "dg_fx.h"
#include <array>

namespace dg {
using Patch = std::array<float, Count>;
typedef float V4 __attribute__((vector_size(16)));
typedef int32_t I4 __attribute__((vector_size(16)));
inline V4 all(float x) { return V4{x, x, x, x}; }
inline V4 soft(V4 x) {                              // a straight line at first, flat from 1.5 on
    const V4 hi = all(1.5f), lo = all(-1.5f);
    x = x > hi ? hi : x; x = x < lo ? lo : x;
    return x - all(4.0f / 27.0f) * x * x * x;
}
constexpr int kPoly = 16, kPhysical = 20, kChase = 64;
enum Machine { mEight, mHybrid, mSixteen, mStation, mPartials, mRaw };

struct EnvCtl { float c[6] = {0}, brk = 0, sus = 0, delay = 0; };          // c: what is left of each stage's way after a tick
struct SourceCtl {
    int wave = 0, cyc = 0, curve = 0, zone = 0;                              // cyc: its number among the cyclic waves, -1 for a sample
    float level = 0, pan = 0, pitch = 0, vib = 1, abend = 1;
    bool on = false, needed = false;
    EnvCtl env;
};
struct FilterCtl { float cut = 13, res = 0, env = 0, key = 0, vel = 0, time = 0; EnvCtl e; };
struct Ctl {
    SourceCtl s[4];
    FilterCtl f[2];
    int machine = 3, route = 0, voices = 8, split = 60, sw = 90, vshape = 0, lshape = 0;
    bool mono = false, legato = false, synced = false;
    float ring[2] = {0, 0}, grain = 0, drive = 0, press = 0, wheel = 0, vrate = 0, vfade = 0, vdepth = 0, lrate = 0, lfade = 0;
    float lf[2] = {0, 0}, lamp = 0, lpan = 0, bstart = 0, bend2 = 0, btick = 1, bvel = 0, glide = 0, vel = 0, drift = 0, wvib = 0, pvib = 0, plev = 0, vatk = 0;
    float dt = 0, sr = 44100, beats = 0, bpm = 120;
    bool sync[2] = {false, false}, wide[2] = {false, false};
    float sweep[2] = {0, 0}, width[2] = {0, 0}, lwidth = 0, ewidth = 0, pairs = 0, inside = 0, lbal = 0, wbal = 0;
    int chase = 0, repeats = 0;
    float chaseTicks = 1, chaseLevel = 0;
};
struct Hands { float bend = 0, wheel = 0, press = 0, poly[128] = {0}; };

// ---- settings -> numbers ----------------------------------------------------------------------------------------------
inline float shape(int k) { return k == 1 ? 1.4663f : 5.3033f; }           // ln((1 + o) / o): the attack is nearly straight, the rest falls away
inline float left(float ms, int stage, float dt) { return std::exp(-shape(stage) * dt / std::max(0.0002f, ms * 0.001f)); }
inline void deriveEnv(EnvCtl& e, const Patch& p, int atk, float atkAdd, float atkMul, float relMul, float dt) {      // atk: the attack's index; decay, break, slope, sustain, release follow
    e.c[1] = p[atk] * atkMul + atkAdd <= 1.05f ? 0.0f : left(p[atk] * atkMul + atkAdd, 1, dt);
    e.c[2] = left(p[atk + 1], 2, dt); e.brk = 0.01f * p[atk + 2];
    e.c[3] = left(p[atk + 3], 3, dt); e.sus = 0.01f * p[atk + 4];
    e.c[5] = left(std::min(60000.0f, p[atk + 5] * relMul), 5, dt);
    e.brk *= e.brk; e.sus *= e.sus;
}
inline void derive(const Patch& p, Ctl& c, OutSet& o, float sr, float bpm) {
    auto pick = [&](int i, int top) { return std::min(top, std::max(0, int(p[i] + 0.5f))); };
    const float dt = TICK / sr, atk = 0.02f * p[kpatk], rel = 0.02f * p[kprel];
    c.dt = dt; c.sr = sr; c.bpm = bpm;
    c.machine = pick(kmachine, 5); c.grain = 0.01f * p[kgrain];
    c.ring[0] = 0.01f * p[kam12]; c.ring[1] = 0.01f * p[kam34];
    const float atkMul = std::exp2(4 * atk), atkAdd = atk > 0 ? 500.0f * atk * atk * std::sqrt(atk) : 0.0f, relMul = std::exp2(5 * rel);
    float weight = 0, mean = 0, place[4];
    int n = 0;
    for (int k = 0; k < 4; k++) {
        const int b = ks1wave + k * kPerSource;
        SourceCtl& s = c.s[k];
        s.wave = pick(b, kWaves - 1);
        s.cyc = cycleOf(s.wave);
        s.level = 0.0001f * p[b + 1] * p[b + 1]; s.on = s.level > 0;
        s.pan = 0.01f * p[b + 5]; s.pitch = std::floor(p[b + 2] + 0.5f) + 0.01f * p[b + 3];
        s.curve = pick(b + 6, 7); s.zone = pick(b + 7, 5);
        deriveEnv(s.env, p, b + 8, atkAdd, atkMul, relMul, dt);
        s.env.delay = p[b + 4] <= 1.05f ? 0.0f : 0.001f * p[b + 4] / dt;
        s.vib = 0.01f * p[b + 14]; s.abend = 0.01f * p[b + 15];
        place[k] = 0;
        if (s.on) place[k] = float(n++);
    }
    // DETUNE and SPREAD share the sounding sources out evenly around their common centre, so one source stays put and in tune.
    static const float kSide[4] = {-1, 1, -0.45f, 0.45f};
    for (int k = 0; k < 4; k++) if (c.s[k].on) { place[k] = n > 1 ? kSide[int(place[k])] : 0; weight += c.s[k].level; mean += c.s[k].level * place[k]; }
    if (weight > 0) mean /= weight;
    for (int k = 0; k < 4; k++) if (c.s[k].on) {
        c.s[k].pitch += (place[k] - mean) * 0.0025f * p[kdetune];
        c.s[k].pan = clampf(c.s[k].pan + (place[k] - mean) * 0.007f * p[kspread], -1, 1);
    }
    for (int k = 0; k < 2; k++) {
        c.sync[k] = p[ksync12 + 2 * k] > 0.5f; c.sweep[k] = std::floor(p[ksweep2 + 2 * k] + 0.5f);
        c.width[k] = 0.01f * p[kwidth12 + k];
        c.wide[k] = c.width[k] > 0 || p[klwidth] > 0 || p[kewidth] != 0;
    }
    c.lwidth = 0.005f * p[klwidth]; c.ewidth = 0.01f * p[kewidth];
    c.pairs = 0.01f * p[kbalpair]; c.inside = 0.01f * p[kbalin]; c.lbal = 0.01f * p[klbal]; c.wbal = 0.01f * p[kwbal];
    static const float chases[9] = {2, 1.5f, 1, 0.75f, 2 / 3.0f, 0.5f, 0.375f, 1 / 3.0f, 0.25f};
    c.chase = pick(kchase, 3); c.repeats = pick(kccount, 8); c.chaseLevel = 0.01f * p[kclevel];
    c.chaseTicks = std::max(1.0f, chases[pick(kctime, 8)] * 60.0f / bpm / dt);
    for (int k = 0; k < 4; k++) c.s[k].needed = c.s[k].on || ((k & 1) == 0 && c.ring[k / 2] > 0 && c.s[k + 1].on);
    for (int k = 0; k < 2; k++) {
        const int b = kf1cut + k * kPerFilter, e = kf1atk + k * kPerFenv;
        FilterCtl& f = c.f[k];
        f.cut = std::log2(std::max(20.0f, p[b])) + 0.07f * p[kbright];
        f.res = 0.01f * p[b + 1];
        f.env = 7.0f * clampf(0.01f * p[b + 2] + 0.01f * p[kpush], -1.2f, 1.2f);
        f.key = 0.01f * p[b + 3] / 12.0f;
        deriveEnv(f.e, p, e, atkAdd, atkMul, relMul, dt);
        f.vel = 0.01f * p[e + 6]; f.time = 0.01f * p[e + 7];
        c.lf[k] = 0.04f * p[klf1 + k];
    }
    c.route = pick(kroute, 2); c.drive = 0.01f * p[kfdrive]; c.press = 0.04f * p[kfpress]; c.wheel = 0.05f * p[kfwheel];
    c.vrate = p[kvrate] * dt; c.vshape = pick(kvshape, 3); c.vfade = p[kvdelay] <= 1.05f ? 1e9f : dt / (0.001f * p[kvdelay]);
    auto sq = [](float x) { return 2.0f * x * x * 0.0001f; };
    c.vdepth = sq(p[kvdepth]); c.wvib = sq(p[kwvib]); c.pvib = sq(p[kpvib]);
    static const float beats[10] = {0, 16, 8, 4, 2, 1, 0.75f, 0.5f, 1 / 3.0f, 0.25f};
    const int sync = pick(klsync, 9);
    c.beats = beats[sync]; c.synced = sync > 0;
    c.lrate = c.synced ? bpm / 60.0f / c.beats * dt : p[klrate] * dt;
    c.lshape = pick(klshape, 3); c.lfade = p[klfade] <= 1.05f ? 1e9f : dt / (0.001f * p[klfade]);
    c.lamp = 0.01f * p[klamp]; c.lpan = 0.01f * p[klpan];
    c.bstart = p[kbstart]; c.bend2 = p[kbend2]; c.btick = left(p[kbtime], 2, dt); c.bvel = 0.01f * p[kbvel];
    static const int voices[7] = {1, 1, 4, 6, 8, 12, 16};
    const int v = pick(kvoices, 6);
    c.voices = voices[v]; c.mono = v < 2; c.legato = v == 1;
    c.glide = p[kglide] <= 1.05f ? 1.0f : std::min(1.0f, dt / (0.001f * p[kglide]));
    c.split = pick(ksplit, 127); c.sw = pick(kswitch, 127);
    c.vel = 0.01f * p[kvel]; c.drift = 0.01f * p[kdrift]; c.plev = 0.01f * p[kplev]; c.vatk = 0.01f * p[kvatk];
    for (int k = 0; k < 4; k++) c.s[k].pitch += 12.0f * std::floor(p[koctave] + 0.5f);
    const float fx = 0.01f * p[kfxmix];
    for (int k = 0; k < 2; k++) {
        const int b = kx1type + k * kPerFx;
        o.fx[k].type = pick(b, 15); o.fx[k].time = 0.01f * p[b + 1]; o.fx[k].tone = 0.01f * p[b + 2]; o.fx[k].depth = 0.01f * p[b + 3];
        o.fx[k].mix = 0.01f * p[kx1mix + k] * fx;
    }
    o.parallel = p[kplace] > 0.5f; o.bpm = bpm;
    auto db = [](float x) { return std::pow(10.0f, x / 20); };
    o.low = db(p[klow]); o.mid = db(p[kmid]); o.high = db(p[khigh]); o.width = 0.01f * p[kwidth];
    o.volume = p[kvolume] <= -39.95f ? 0.0f : 2.0f * db(p[kvolume]);
}

// ---- one envelope -----------------------------------------------------------------------------------------------------
struct Env {
    int stage = 6;                                  // 0 delay, 1 attack, 2 decay, 3 slope, 4 sustain, 5 release, 6 over
    float v = 0, from = 0, p = 0, wait = 0;
    void start(float delay) { wait = delay; stage = delay > 0 ? 0 : 1; from = v; p = 0; }
    void go(int s) { stage = s; from = v; p = 0; }
    void release() { if (stage == 0 && v <= 0) stage = 6; else if (stage < 5) go(5); }
    static float to(int s, const EnvCtl& c) { return s == 1 ? 1.0f : s == 2 ? c.brk : s == 3 ? c.sus : 0.0f; }
    float tick(const EnvCtl& c, float speed, float attack) {              // speed 1 = as set; attack: more = slower
        if (stage == 0) { wait -= 1; if (wait > 0) return v; go(1); }
        if (stage == 6) return v = 0;
        if (stage == 4) return v += 0.05f * (c.sus - v);
        const float over = stage == 1 ? 1.30f : 1.005f;
        float k = c.c[stage], q = stage == 1 ? speed / attack : speed;
        if (stage == 1 && k == 0 && attack > 1.01f) k = 0.12f;
        if (q != 1.0f && k > 0) k = std::exp2(std::log2(k) * q);
        p = over - (over - p) * k;
        if (p >= 1) {
            v = to(stage, c);
            if (stage == 5) { stage = 6; v = 0; } else go(stage + 1);
        } else v = from + (to(stage, c) - from) * p;
        return v;
    }
};

struct Rng { uint32_t s = 0x2545F491u; float next() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return float(s >> 8) * (1.0f / 16777216.0f); } };
inline float wavelet(int shape, float ph, float held) {
    switch (shape) {
    case 0: return ph < 0.25f ? 4 * ph : ph < 0.75f ? 2 - 4 * ph : 4 * ph - 4;
    case 1: return 1 - 2 * ph;
    case 2: return ph < 0.5f ? 1.0f : -1.0f;
    default: return held;
    }
}

struct Source {
    int wave = 0, cyc = 0;                          // the wave the note began with
    float carry = 0, width = -1;                    // sync: the second half of a corner; the pulse width now
    bool alive = false, half = false;
    uint32_t phase = 0;                             // cyclic
    const Zone* zone = nullptr;                     // sampled
    uint64_t pos = 0, inc = 0;
    float gain = 0, amp = 0, pitch = -999, key = 60;
    Env env;
    V4 mix = {0, 0, 0, 0};
};

struct Voice {
    Source s[4];
    Env fenv[2];
    int note = -1;
    bool down = false, held = false, active = false, choke = false, fresh = true;
    float vel = 0, fade = 1, glide = 0, glideStep = 0, bendNow = 0, vibPh = 0, vibIn = 0, lfoIn = 0, driftPh = 0, driftTo = 0, tune = 0, vibHeld = 0;
    float speed[2] = {1, 1}, attack = 1;
    uint32_t age = 0;
    V4 g = {0, 0, 0, 0}, k = {0, 0, 0, 0}, z1 = {0, 0, 0, 0}, z2 = {0, 0, 0, 0}, z3 = {0, 0, 0, 0}, z4 = {0, 0, 0, 0}, last = {0, 0, 0, 0}, hold = {0, 0, 0, 0};
    float holdPh = 1, outL = 1, outR = 1, gate = 0;                         // gate: ticks a repeat is still held, 0 = a played key
    V4 thruHold = {0, 0, 0, 0};
};
struct Repeat { float wait = 0, vel = 0; int note = -1, left = 0, turn = 0; };       // a note waiting to be played again

class Engine {
    Voice v_[kPhysical];
    Rng rng_;
    uint32_t clock_ = 0;
    Repeat chase_[kChase];
    int stack_[32], depth_ = 0;
    float stackVel_[32], lastPitch_ = -1, lfoPh_ = 0, lfoHeld_ = 0, cutSm_[2] = {-1, -1}, resSm_[2] = {0, 0};
    const Cycles& cyc_;
    const SampleRom& rom_;

  public:
    Drawn drawn;
    float meter[4] = {0, 0, 0, 0};

    Engine() : cyc_(cycles()), rom_(samples()) {}
    void reset() {
        for (Voice& v : v_) v = Voice();
        for (Repeat& r : chase_) r = Repeat();
        depth_ = 0; lastPitch_ = -1; lfoPh_ = 0; cutSm_[0] = cutSm_[1] = -1;
        for (float& m : meter) m = 0;
    }
    bool busy() const { for (const Voice& v : v_) if (v.active) return true; for (const Repeat& r : chase_) if (r.left > 0) return true; return false; }
    void lockLfo(double ppq, const Ctl& c) { if (c.synced) { double x = ppq / c.beats; lfoPh_ = float(x - std::floor(x)); } }

    void noteOn(int note, float vel, const Ctl& c) {
        if (c.mono) {
            for (int i = 0; i < depth_; i++) if (stack_[i] == note) { drop(i); break; }
            if (depth_ == 32) drop(0);
            stack_[depth_] = note; stackVel_[depth_++] = vel;
            if (c.legato) for (Voice& v : v_) if (v.active && v.down && !v.choke) { slide(v, note, c); return; }
        }
        for (Voice& v : v_) if (v.active && !v.choke && (c.mono || (v.note == note && v.gate <= 0))) v.choke = true;     // the same key again (or, played singly, any key): the old note makes room
        begin(note, vel, c, c.chase >= 2 && !c.mono ? 3 : 15);
        if (c.chase && !c.mono && c.repeats > 0 && c.chaseLevel > 0) {
            Repeat* to = nullptr;
            for (Repeat& r : chase_) if (r.left > 0 && r.note == note) to = &r;      // the key again: its row starts over
            for (Repeat& r : chase_) if (!to && r.left <= 0) to = &r;
            if (to) { to->note = note; to->vel = vel * c.chaseLevel; to->left = c.repeats; to->turn = 1; to->wait = c.chaseTicks; }
        }
    }
    void noteOff(int note, bool pedal, const Ctl& c) {
        if (c.mono) {
            bool top = depth_ > 0 && stack_[depth_ - 1] == note;
            for (int i = 0; i < depth_; i++) if (stack_[i] == note) { drop(i); break; }
            if (top && depth_ > 0) {                                       // back to the key that is still held
                const int back = stack_[depth_ - 1];
                if (c.legato) { for (Voice& v : v_) if (v.active && v.down && !v.choke) { slide(v, back, c); return; } }
                for (Voice& v : v_) if (v.active && !v.choke) v.choke = true;
                begin(back, stackVel_[depth_ - 1], c);
                return;
            }
        }
        for (Voice& v : v_) if (v.active && v.down && v.gate <= 0 && v.note == note) { v.down = false; if (pedal) v.held = true; else let(v); }
    }
    void pedalUp() { for (Voice& v : v_) if (v.active && v.held) { v.held = false; if (!v.down) let(v); } }
    void allOff() { depth_ = 0; for (Repeat& r : chase_) r = Repeat(); for (Voice& v : v_) if (v.active) { v.down = v.held = false; v.choke = true; } }

  private:
    void drop(int i) { for (; i + 1 < depth_; i++) { stack_[i] = stack_[i + 1]; stackVel_[i] = stackVel_[i + 1]; } depth_--; }
    static void let(Voice& v) { for (Source& s : v.s) s.env.release(); for (Env& e : v.fenv) e.release(); }
    void slide(Voice& v, int note, const Ctl& c) {
        const float now = v.note + v.glide;
        v.note = note; v.glide = now - note; v.glideStep = c.glide >= 1 ? 0 : v.glide * c.glide;
        if (c.glide >= 1) v.glide = 0;
        lastPitch_ = float(note);
    }
    void begin(int note, float vel, const Ctl& c, int mask = 15, float gate = 0) {       // mask: which sources may sound
        int sounding = 0;
        for (const Voice& v : v_) if (v.active && !v.choke) sounding++;
        while (sounding >= c.voices) {                                     // the oldest released note goes first, then the oldest of all
            Voice* old = nullptr;
            for (Voice& v : v_) if (v.active && !v.choke) {
                const bool freeV = !v.down && !v.held, freeO = old && !old->down && !old->held;
                if (!old || (freeV && !freeO) || (freeV == freeO && int32_t(v.age - old->age) < 0)) old = &v;
            }
            if (!old) break;
            old->choke = true; sounding--;
        }
        Voice* to = nullptr;
        for (Voice& v : v_) if (!v.active) { to = &v; break; }
        if (!to) { for (Voice& v : v_) if (v.choke && (!to || v.fade < to->fade)) to = &v; if (!to) to = &v_[0]; }
        Voice& v = *to;
        v = Voice();
        v.note = note; v.vel = vel; v.down = true; v.active = true; v.age = clock_++; v.gate = gate;
        if (c.glide < 1 && lastPitch_ >= 0) { v.glide = lastPitch_ - note; v.glideStep = v.glide * c.glide; }
        lastPitch_ = float(note);
        v.tune = 0.06f * c.drift * (2 * rng_.next() - 1); v.driftPh = rng_.next();
        v.bendNow = c.bstart * (1 - c.bvel * (1 - vel));
        v.attack = std::exp2(5 * c.vatk * (1 - vel));
        const float v127 = vel * 127.0f, across = clampf((v127 - c.sw + 24) / 48.0f, 0, 1), keys = clampf((note - c.split + 6.5f) / 13.0f, 0, 1);
        bool any = false;
        for (int k = 0; k < 4; k++) {
            const SourceCtl& sc = c.s[k];
            Source& s = v.s[k];
            float g = 1 - c.vel + c.vel * std::pow(vel, sc.curve == 1 ? 0.8f : sc.curve == 2 ? 3.2f : 1.7f);
            if (sc.curve == 3) g = 1;
            else if (sc.curve == 4) g = v127 + 0.5f >= c.sw ? g : 0;
            else if (sc.curve == 5) g = v127 + 0.5f < c.sw ? g : 0;
            else if (sc.curve == 6) g *= std::sqrt(across);
            else if (sc.curve == 7) g *= std::sqrt(1 - across);
            if (sc.zone == 1 && note >= c.split) g = 0;
            if (sc.zone == 2 && note < c.split) g = 0;
            if (sc.zone == 3) g *= std::sqrt(1 - keys);
            if (sc.zone == 4) g *= std::sqrt(keys);
            if (!(mask >> k & 1)) g = 0;
            s.gain = g; s.wave = sc.wave; s.cyc = sc.cyc; s.key = sc.zone == 5 ? 60.0f : float(note);
            s.alive = g > 0 && sc.needed;
            if (s.alive && s.cyc < 0) s.alive = findZone(s, sc.zone == 5 ? 60 : note, std::floor(sc.pitch + 0.5f));
            if (!s.alive) continue;
            any = true;
            s.env.start(sc.env.delay);
            if (sc.env.delay <= 0 && sc.env.c[1] == 0 && s.cyc < 0 && v.attack <= 1.01f) s.env.v = 1;      // a sample brings its own start
        }
        for (int k = 0; k < 2; k++) { v.fenv[k].start(0); v.speed[k] = std::exp2(c.f[k].time * (note - 60) / 18.0f); }
        if (!any) v.active = false;
    }
    bool findZone(Source& s, int note, float shift) const {
        if (!rom_.ok) return false;
        const Sound& snd = rom_.sounds[size_t(pcmOf(s.wave))];
        int key = note;
        if (snd.flags & 1) { key = 36 + (((note - 36) % 24) + 24) % 24; s.key = float(key); }
        else key = int(note + shift);
        const Zone* z = &rom_.zones[snd.first];
        for (uint32_t i = 0; i + 1 < snd.count && float(key) > z->top + 0.01f; i++) z++;
        s.zone = z; s.pos = 0;
        s.half = false;
        return true;
    }

    // ---- reading the waves --------------------------------------------------------------------------------------------
    static void readCycle(const float* t, int shift, uint32_t& phase, uint32_t inc, float* out) {
        const int frac = 32 - shift;
        uint32_t ph = phase;
        for (int i = 0; i < TICK; i++) {
            const float* q = t + (ph >> shift);
            const float f = float((ph << frac) >> 8) * (1.0f / 16777216.0f), a = q[-1], b = q[0], c = q[1], d = q[2];
            out[i] = b + 0.5f * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)));
            ph += inc;
        }
        phase = ph;
    }
    // The long way round, for sync and pulse width. A pulse is a wave less a shifted copy of itself (for the square: two saws,
    // so width 0 is the plain square); sync starts the wave again whenever the first source begins a period, and the corner
    // that makes is rounded over the two samples round it. The rough machines leave the corner as it falls.
    void readBent(Source& s, bool rough, uint32_t inc, float w1, bool sync, uint32_t mph, uint32_t minc, float* out) const {
        const bool square = s.cyc == 3, drawnW = s.cyc == kDrawn;
        if (s.width < 0) s.width = w1;
        const float w0 = s.width;
        s.width = w1;
        const bool wide = w0 > 0 || w1 > 0;
        const int wave = square && wide ? 2 : s.cyc;
        const float* t = nullptr;
        int shift = 25;
        uint32_t start = 0;                                                // where sync begins the wave: just past its own steep edge, or that edge would escape the rounding
        if (rough) t = drawnW ? drawn.raw : cyc_.raw[wave];
        else {
            const float room = 2147483648.0f / float(std::max<uint32_t>(1, inc));
            int lv = drawnW ? 10 : 0;
            while (lv < NLEV - 1 && float(Cycles::harmonics(lv)) > room) lv++;
            t = drawnW ? drawn.at(lv) : cyc_.at(wave, lv); shift = drawnW ? 23 : cyc_.shift[lv];
            start = uint32_t(4294967296.0f * std::min(0.06f, 0.5f / float(Cycles::harmonics(lv) + 1)));
        }
        const int frac = 32 - shift;
        auto one = [&](uint32_t ph) {
            if (rough) return t[ph >> 25];
            const float* q = t + (ph >> shift);
            const float f = float((ph << frac) >> 8) * (1.0f / 16777216.0f), a = q[-1], b = q[0], c = q[1], d = q[2];
            return b + 0.5f * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)));
        };
        auto shape = [&](float w, float& duty, float& m, float& g) {
            duty = 0.5f - 0.46f * w; m = square ? 1.0f : std::min(1.0f, 6 * w);
            const float full = 0.577f * std::sqrt(std::sqrt(0.25f / (duty * (1 - duty))));
            g = square ? full : 1 + m * (full - 1);
        };
        float du = 0.5f, m = 0, g = 1, d1 = 0.5f, m1 = 0, g1 = 1;
        if (wide) { shape(w0, du, m, g); shape(w1, d1, m1, g1); }
        const float dd = (d1 - du) / TICK, dm = (m1 - m) / TICK, dg = (g1 - g) / TICK;
        auto val = [&](uint32_t ph) { return wide ? g * (one(ph) - m * one(ph + uint32_t(du * 4294967040.0f))) : one(ph); };
        uint32_t ph = s.phase;
        float carry = sync && !rough ? s.carry : 0;
        for (int i = 0; i < TICK; i++) {
            if (wide) { du += dd; m += dm; g += dg; }
            out[i] = val(ph) + carry;
            carry = 0;
            const uint32_t next = mph + minc;
            if (sync && next < mph) {                                      // the first source starts again before the next sample
                const float at = float(0u - mph) / float(minc);
                if (!rough) {
                    const float h = val(start) - val(ph + uint32_t(at * float(inc)));
                    out[i] += 0.5f * h * (1 - at) * (1 - at); carry = -0.5f * h * at * at;
                }
                ph = start + uint32_t((1 - at) * float(inc));
            } else ph += inc;
            mph = next;
        }
        s.phase = ph; s.carry = carry;
    }
    bool readSample(Source& s, bool eight, float* out) const {              // false when a one-shot has ended
        const Zone& z = *s.zone;
        const int16_t* d = rom_.data.data() + (s.half ? z.half : z.start);
        const uint32_t len = s.half ? z.length / 2 : z.length, loop = s.half ? z.loop / 2 : z.loop;
        const uint64_t back = uint64_t(len - loop) << 32;
        uint64_t pos = s.pos;
        const uint64_t inc = s.inc;
        bool going = true;
        for (int i = 0; i < TICK; i++) {
            uint32_t at = uint32_t(pos >> 32);
            if (at >= len) {
                if (!loop) { for (; i < TICK; i++) out[i] = 0; going = false; break; }
                do { pos -= back; at = uint32_t(pos >> 32); } while (at >= len);
            }
            const int16_t* q = d + at;
            if (eight) out[i] = float((q[0] + 128) >> 8) * (1.0f / 128.0f);
            else {
                const float f = float(uint32_t(pos) >> 8) * (1.0f / 16777216.0f), a = q[-1], b = q[0], c = q[1], e = q[2];
                out[i] = (b + 0.5f * f * (c - a + f * (2 * a - 5 * b + 4 * c - e + f * (3 * (b - c) + e - a)))) * (1.0f / 32768.0f);
            }
            pos += inc;
        }
        s.pos = pos;
        return going;
    }
    void setPitch(Source& s, float pitch, const Ctl& c) const {
        if (pitch == s.pitch) return;
        s.pitch = pitch;
        if (s.cyc >= 0) {
            const float hz = std::min(440.0f * std::exp2((pitch - 69) / 12), 0.45f * c.sr);
            s.inc = uint64_t(double(hz) / c.sr * 4294967296.0);
            return;
        }
        double r = double(std::exp2((pitch - s.zone->root) / 12)) * SampleRom::kRate / c.sr;
        const bool want = s.zone->half && r > (s.half ? 1.35 : 1.5);
        if (want != s.half) { s.pos = want ? s.pos >> 1 : s.pos << 1; s.half = want; }
        if (s.half) r *= 0.5;
        s.inc = uint64_t(std::min(r, 64.0) * 4294967296.0);
    }

    void voiceTick(Voice& v, const Ctl& c, const Hands& h, float lfo, float* L, float* R) {
        const float press = std::max(h.press, h.poly[v.note & 127]);
        // pitch
        v.glide = std::fabs(v.glide) <= std::fabs(v.glideStep) || v.glideStep == 0 ? 0.0f : v.glide - v.glideStep;
        v.bendNow = v.down || v.held ? v.bendNow * c.btick : c.bend2 + (v.bendNow - c.bend2) * c.btick;
        if (std::fabs(v.bendNow) < 1e-4f && (v.down || c.bend2 == 0)) v.bendNow = 0;
        v.vibIn = std::min(1.0f, v.vibIn + c.vfade); v.lfoIn = std::min(1.0f, v.lfoIn + c.lfade);
        v.vibPh += c.vrate;
        if (v.vibPh >= 1) { v.vibPh -= std::floor(v.vibPh); v.vibHeld = 2 * rng_.next() - 1; }
        const float vib = (c.vdepth * v.vibIn * v.vibIn + c.wvib * h.wheel + c.pvib * press) * wavelet(c.vshape, v.vibPh, v.vibHeld);
        v.driftPh += 0.31f * c.dt;
        const float drift = v.tune + 0.05f * c.drift * fastSin(v.driftPh), common = v.glide + h.bend + drift;
        // level
        float out = (1 + c.plev * press) * (1 - c.lamp * v.lfoIn * (0.5f - 0.5f * lfo));
        if (v.choke) { v.fade -= c.dt / 0.004f; if (v.fade <= 0) { v.fade = 0; } }
        out *= v.fade;
        const float pan = c.lpan * v.lfoIn * lfo, oL = out * std::sqrt(std::max(0.0f, 1 - pan)), oR = out * std::sqrt(std::max(0.0f, 1 + pan));
        if (v.fresh) { v.outL = oL; v.outR = oR; }

        // sources
        const bool eight = c.machine == mEight || c.machine == mRaw, apart = c.machine == mPartials;
        if (v.gate > 0) { v.gate -= 1; if (v.gate <= 0) { v.gate = 1e-6f; if (v.down) { v.down = false; let(v); } } }
        // the balance: what one side loses the other keeps
        const float x = clampf(c.pairs + c.lbal * v.lfoIn * lfo + c.wbal * h.wheel, -1, 1), y0 = clampf(c.inside, -1, 1);
        auto side = [](float b, bool second) { const float g = std::min(1.0f, second ? 1 + b : 1 - b); return g * g; };
        const float bal[4] = {side(x, false) * side(y0, false), side(x, false) * side(y0, true), side(x, true) * side(y0, false), side(x, true) * side(y0, true)};
        uint32_t mph[2] = {0, 0}, minc[2] = {0, 0};                       // sync: where the first source of a pair is, and its step
        float buf[4][TICK];
        V4 bus[TICK], thru[TICK];
        for (V4& b : bus) b = all(0);
        bool any = false;                                                  // samples on their way round the filters
        if (apart) for (V4& b : thru) b = all(0);
        bool alive = false;
        for (int k = 0; k < 4; k++) {
            Source& s = v.s[k];
            const SourceCtl& sc = c.s[k];
            const int pair = k / 2;
            const bool ring = (k & 1) && c.ring[pair] > 0, first = !(k & 1) && c.sync[pair] && s.cyc >= 0;
            const float bend = vib * sc.vib + v.bendNow * sc.abend + ((k & 1) && c.sweep[pair] != 0 ? c.sweep[pair] * v.fenv[pair].v : 0.0f);
            if (first) { setPitch(s, (sc.zone == 5 ? s.key + sc.pitch + common - v.glide : v.note + sc.pitch + common) + bend, c); mph[pair] = s.phase; minc[pair] = uint32_t(s.inc); }
            if (!s.alive) { if (!(k & 1)) for (float& q : buf[k]) q = 0; if (first) s.phase += TICK * minc[pair]; continue; }
            const float was = s.env.v, now = s.env.tick(sc.env, 1.0f, v.attack);
            if (s.env.stage == 6) s.alive = false; else alive = true;
            if (s.env.stage == 4 && now < 1e-5f && sc.env.sus <= 0) s.alive = false;
            if (was <= 0 && now <= 0) { for (float& q : buf[k]) q = 0; s.amp = 0; if (first) s.phase += TICK * minc[pair]; continue; }
            if (s.cyc >= 0 && sc.cyc >= 0 && s.wave != sc.wave) { s.wave = sc.wave; s.cyc = sc.cyc; }
            float pitch;
            if (isLoop(s.wave) && sc.zone == 5) pitch = 60 + 12 * std::log2(c.bpm / 120.0f) + sc.pitch;      // a rhythm loop at the song's tempo
            else if (sc.zone == 5 || isKit(s.wave)) pitch = s.key + sc.pitch + common - v.glide;      // drums and One Pitch stay where they are
            else pitch = v.note + sc.pitch + common;
            setPitch(s, pitch + bend, c);
            float* b = buf[k];
            if (s.cyc >= 0) {
                const uint32_t inc = uint32_t(s.inc);
                const bool sync = (k & 1) && minc[pair] > 0;
                if (sync || c.wide[pair]) {
                    const float w = c.wide[pair] ? clampf(c.width[pair] + c.lwidth * v.lfoIn * (1 + lfo) + c.ewidth * v.fenv[pair].v, 0, 1) : 0.0f;
                    readBent(s, eight, inc, w, sync, mph[pair], minc[pair], b);
                } else if (eight) {
                    const float* t = s.cyc == kDrawn ? drawn.raw : cyc_.raw[s.cyc];
                    uint32_t ph = s.phase;
                    for (int i = 0; i < TICK; i++) { b[i] = t[ph >> 25]; ph += inc; }
                    s.phase = ph;
                } else {
                    const float room = 2147483648.0f / float(inc);        // harmonics under half the sample rate
                    int lv = s.cyc == kDrawn ? 10 : 0;
                    while (lv < NLEV - 1 && float(Cycles::harmonics(lv)) > room) lv++;
                    readCycle(s.cyc == kDrawn ? drawn.at(lv) : cyc_.at(s.cyc, lv), s.cyc == kDrawn ? 23 : cyc_.shift[lv], s.phase, inc, b);
                }
            } else if (!readSample(s, eight, b)) s.alive = false;
            const float a0 = v.fresh ? was * s.gain : s.amp, a1 = now * s.gain, da = (a1 - a0) * (1.0f / TICK);
            s.amp = a1;
            float a = a0;
            for (int i = 0; i < TICK; i++) { a += da; b[i] *= a; }
            if (ring) { const float wet = 7.0f * c.ring[k / 2], dry = 1 - c.ring[k / 2]; for (int i = 0; i < TICK; i++) b[i] *= dry + wet * buf[k - 1][i]; }
            // level and place: lanes are filter 1 left, right, filter 2 left, right
            const bool past = apart && s.cyc < 0;
            const float lvl = sc.level * bal[k], gl = lvl * std::sqrt(1 - sc.pan), gr = lvl * std::sqrt(1 + sc.pan);
            const V4 to = c.route == 0 && k >= 2 && !past ? V4{0, 0, gl, gr} : V4{gl, gr, 0, 0};
            if (v.fresh) s.mix = to;
            const V4 step = (to - s.mix) * all(1.0f / TICK);
            V4 m = s.mix;
            V4* into = past ? thru : bus;
            any = any || past;
            if (sc.on) for (int i = 0; i < TICK; i++) { m += step; into[i] += m * all(b[i]); }
            s.mix = to;
            meter[k] = std::max(meter[k], lvl * a1);
        }

        if (c.grain > 0) {
            const float inc = std::min(1.0f, (44100.0f * std::exp2(-3.4f * c.grain)) / c.sr), q = std::exp2(11.0f - 7.0f * c.grain), iq = 1 / q;
            for (int i = 0; i < TICK; i++) {
                v.holdPh += inc;
                if (v.holdPh >= 1) {
                    v.holdPh -= 1;
                    const V4 x = bus[i] * all(q);
                    v.hold = V4{std::floor(x[0] + 0.5f), std::floor(x[1] + 0.5f), std::floor(x[2] + 0.5f), std::floor(x[3] + 0.5f)} * all(iq);
                    if (any) { const V4 z = thru[i] * all(q); v.thruHold = V4{std::floor(z[0] + 0.5f), std::floor(z[1] + 0.5f), 0, 0} * all(iq); }
                }
                bus[i] = v.hold;
                if (any) thru[i] = v.thruHold;
            }
        }
        if (c.drive > 0) {
            const float g = 1 + 14 * c.drive * c.drive, comp = 1 / std::pow(g, 0.62f);
            for (V4& b : bus) b = soft(b * all(g)) * all(comp);
        }

        // filters
        float g[2], res[2];
        for (int k = 0; k < 2; k++) {
            const FilterCtl& f = c.f[k];
            const float e = v.fenv[k].tick(f.e, v.speed[k], v.attack);
            const float oct = cutSm_[k] + f.key * (v.note + v.glide - 60) + f.env * (1 - f.vel * (1 - v.vel)) * e + c.lf[k] * v.lfoIn * lfo + c.press * press + c.wheel * h.wheel;
            const float hz = clampf(std::exp2(clampf(oct, 4.3f, 14.6f)), 20.0f, std::min(20000.0f, 0.44f * c.sr));
            g[k] = std::tan(kPi * hz / c.sr); res[k] = resSm_[k];
        }
        const V4 gTo = {g[0], g[0], g[1], g[1]};
        V4 kTo;
        const bool ladder = c.machine == mHybrid || c.machine == mRaw;     // Raw Hybrid rings but never quite whistles
        if (ladder) kTo = V4{res[0], res[0], res[1], res[1]} * all(c.machine == mRaw ? 3.55f : 4.05f);
        else if (apart) { const float a = 1.41f * std::pow(0.11f, res[0]), b = 1.41f * std::pow(0.11f, res[1]); kTo = V4{a, a, b, b}; }
        else if (c.machine == mSixteen) { const float a = 1.41f * std::pow(0.028f, res[0]), b = 1.41f * std::pow(0.028f, res[1]); kTo = V4{a, a, b, b}; }
        else kTo = all(1.41f);
        if (v.fresh) { v.g = gTo; v.k = kTo; }
        const V4 dg = (gTo - v.g) * all(1.0f / TICK), dk = (kTo - v.k) * all(1.0f / TICK);
        const bool series = c.route == 1;
        V4 y = v.last;
        if (ladder) {
            const V4 one = all(1);
            // the pass gains, worked out at both ends of the tick
            auto gains = [&](V4 gg, V4 kk, V4& G, V4& N) { G = gg / (one + gg); N = one / (one + kk * G * G * G * G); };
            V4 G0, N0, G1, N1;
            gains(v.g, v.k, G0, N0); gains(gTo, kTo, G1, N1);
            const V4 dG = (G1 - G0) * all(1.0f / TICK), dN = (N1 - N0) * all(1.0f / TICK);
            V4 kk = v.k;
            for (int i = 0; i < TICK; i++) {
                G0 += dG; N0 += dN; kk += dk;
                V4 x = bus[i];
                if (series) x += V4{0, 0, y[0], y[1]};
                const V4 b = one - G0;                                     // each pole: y = G x + (1 - G) z
                const V4 S = b * (((v.z1 * G0 + v.z2) * G0 + v.z3) * G0 + v.z4);
                // a little make-up for the bass that resonance takes; the shoulder is the circuit's own overload
                V4 u = soft((x * (one + all(0.45f) * kk) - kk * S) * N0 * all(1.6f)) * all(1 / 1.6f);
                V4 w = (u - v.z1) * G0, o = w + v.z1; v.z1 = o + w; u = o;
                w = (u - v.z2) * G0; o = w + v.z2; v.z2 = o + w; u = o;
                w = (u - v.z3) * G0; o = w + v.z3; v.z3 = o + w; u = o;
                w = (u - v.z4) * G0; o = w + v.z4; v.z4 = o + w;
                y = o; bus[i] = y;
            }
        } else if (c.machine != mEight) {
            const V4 one = all(1), two = all(2);
            auto a1of = [&](V4 gg, V4 kk) { return one / (one + gg * (gg + kk)); };
            V4 a = a1of(v.g, v.k), gg = v.g;
            const V4 da = (a1of(gTo, kTo) - a) * all(1.0f / TICK);
            for (int i = 0; i < TICK; i++) {
                a += da; gg += dg;
                V4 x = bus[i];
                if (series) x += V4{0, 0, y[0], y[1]};
                const V4 a2 = gg * a, a3 = gg * a2, w = x - v.z2, bp = a * v.z1 + a2 * w, lp = v.z2 + a2 * v.z1 + a3 * w;
                v.z1 = two * bp - v.z1; v.z2 = two * lp - v.z2;
                y = lp; bus[i] = y;
            }
        }
        v.g = gTo; v.k = kTo; v.last = y;
        const bool two = c.machine == mEight || c.route == 0, second = c.route == 1 && c.machine != mEight;
        const float dl = (oL - v.outL) * (1.0f / TICK), dr = (oR - v.outR) * (1.0f / TICK);
        float a = v.outL, b = v.outR;
        for (int i = 0; i < TICK; i++) {
            a += dl; b += dr;
            const V4 x = bus[i];
            float l = second ? x[2] : two ? x[0] + x[2] : x[0], r = second ? x[3] : two ? x[1] + x[3] : x[1];
            if (any) { l += thru[i][0]; r += thru[i][1]; }
            L[i] += a * l; R[i] += b * r;
        }
        v.outL = oL; v.outR = oR; v.fresh = false;
        if ((v.choke && v.fade <= 0) || !alive) v.active = false;
    }

  public:
    void tick(const Ctl& c, const Hands& h, float* L, float* R) {
        for (int i = 0; i < TICK; i++) L[i] = R[i] = 0;
        for (int k = 0; k < 2; k++) {
            if (cutSm_[k] < 0) { cutSm_[k] = c.f[k].cut; resSm_[k] = c.f[k].res; }
            cutSm_[k] += 0.12f * (c.f[k].cut - cutSm_[k]); resSm_[k] += 0.12f * (c.f[k].res - resSm_[k]);
        }
        lfoPh_ += c.lrate;
        if (lfoPh_ >= 1) { lfoPh_ -= std::floor(lfoPh_); lfoHeld_ = 2 * rng_.next() - 1; }
        const float lfo = wavelet(c.lshape, lfoPh_, lfoHeld_);
        lfoSm_ += (c.lshape == 0 ? 1.0f : 0.25f) * (lfo - lfoSm_);
        for (float& m : meter) m *= 0.985f;
        for (Repeat& r : chase_) if (r.left > 0) {
            r.wait -= 1;
            if (r.wait > 0) continue;
            if (!c.chase || c.mono) { r.left = 0; continue; }
            const int mask = c.chase == 1 ? 15 : c.chase == 3 || (r.turn & 1) ? 12 : 3;      // Same; Follow: always pair 3 + 4; Answer: in turns
            begin(r.note, std::max(0.01f, r.vel), c, mask, std::max(1.0f, 0.9f * c.chaseTicks));
            r.vel *= c.chaseLevel; r.turn++; r.left--; r.wait += c.chaseTicks;
        }
        for (Voice& v : v_) if (v.active) voiceTick(v, c, h, lfoSm_, L, R);
    }

  private:
    float lfoSm_ = 0;
};
} // namespace dg
