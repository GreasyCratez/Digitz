// GreasyCratez Digitz - sample-and-synthesis synthesizer for Akai MPC standalone, in the manner of the digital synths of
// the late 1980s. All waves, samples and programs are our own.
//
// SPDX-License-Identifier: MIT
//
// Signal flow:
//   MIDI -> 1 to 16 voices, each: four sources (cyclic, drawn or sampled wave; envelope, delay, velocity curve, key zone)
//        -> sync and pulse width -> ring modulation in pairs -> balance -> level and pan -> Grain -> drive -> two filters, side by side or in series
//   -> two effect units, serial or parallel -> low / mid / high -> width -> volume -> soft limit
//   MACHINE changes how waves are read (8 bits without smoothing), which filters are fitted and whether samples pass them.
//   CHASE plays each note again in time.
//
// Files: dg_params.h (generated contract, tools/panel.py), dg_waves.h (waves and the sample ROM), dg_engine.h (voices),
//        dg_fx.h (effects and output), dg_bank.h (programs, tools/bank.py). Numbers and sources: docs/DESIGN.md.
// Parameter 0 is Volume. The last 4 parameters are meters that the plugin sets itself.
#include "dg_engine.h"
#include "dg_bank.h"
#include "mpc_cc_map.h"
#include "gc_preset_report.h"

#include <atomic>
#include <cstdio>

using namespace dg;

class Digitz : public mpc::Plugin
{
    Engine engine_;
    Effects fx_;
    Ctl ctl_;
    OutSet out_;
    Hands hands_;
    Patch last_{};
    float lastBpm_ = 0.0f, sr_ = 44100.0f;
    bool stale_ = true;
    mpc::CcMap ccMap_;
    std::atomic<bool> clearReq_{true};

    float bufL_[TICK]{}, bufR_[TICK]{};             // sound is made TICK samples at a time, whatever the block size
    int bufPos_ = TICK, silent_ = 0, drawClock_ = 0;
    float bend_ = 0, wheelTo_ = 0, pressTo_ = 0, level_ = 1, levelSm_ = 1;
    bool hold_ = false;

    int quiet_ = 0, liveClock_ = 0, shown_[4]{}, tellFrom_ = 0;
    // Read-outs whose text depends on MACHINE or an effect's type: told to the host again when that changes, two a block.
    static constexpr int kTells = 6;
    static const int* tells() { static const int t[kTells] = {kf1cut, kf1res, kf2cut, kf2res, kx1time, kx2time}; return t; }

    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo info;
        info.name = "Digitz";
        info.vendor = "GreasyCratez";
        info.isInstrument = true;
        info.uniqueId = MPC_FOURCC('D', 'g', 't', 'z');
        info.version = 2000; // 0.2.0
        info.numInputs = 0;
        info.numOutputs = 2;
        info.tailSamples = 441000;
        return info;
    }

    void handleMidi(const mpc::MidiEvent& e)
    {
        if (ccMap_.handle(*this, e)) return;
        if (e.isNoteOn())
        {
            hands_.poly[e.note() & 127] = 0.0f;
            engine_.noteOn(e.note(), (float)e.velocity() / 127.0f, ctl_);
            silent_ = 0;
        }
        else if (e.isNoteOff()) engine_.noteOff(e.note(), hold_, ctl_);
        else if (e.isAllNotesOff()) { hold_ = false; engine_.allOff(); }
        else if (e.isPitchBend()) bend_ = clampf((float)e.pitchBend() / 8191.0f, -1.0f, 1.0f);
        else if (e.status() == 0xD0) pressTo_ = (float)e.data[1] / 127.0f;
        else if (e.status() == 0xA0) hands_.poly[e.data[1] & 127] = (float)e.data[2] / 127.0f;
        else if (e.isController())
        {
            const float v = (float)e.controllerValue() / 127.0f;
            if (e.controller() == 1) wheelTo_ = v;
            else if (e.controller() == 11) level_ = v * v;
            else if (e.controller() == 64)
            {
                const bool on = v >= 0.5f;
                if (hold_ && !on) engine_.pedalUp();
                hold_ = on;
            }
        }
    }

    // The meters: at most one round of four about ten times a second, and nothing for 2 s after a load, so an opened project
    // is never marked as changed.
    void lamps(int n)
    {
        if (quiet_ > 0) { quiet_ -= n; tellFrom_ = kTells; return; }
        for (int k = 0; k < 2 && tellFrom_ < kTells; ++k) notifyHostParameterChanged(tells()[tellFrom_++]);
        liveClock_ += n;
        if (liveClock_ < (int)(0.09f * sr_)) return;
        liveClock_ = 0;
        for (int k = 0; k < 4; ++k)
        {
            const float m = engine_.meter[k];                          // 3 dB a step
            const int f = m < 0.0158f ? 0 : std::min(kMeterSteps, std::max(1, kMeterSteps + (int)std::floor(std::log2(m) * 2.0f + 0.5f)));
            if (f == shown_[k]) continue;
            shown_[k] = f;
            set(km1 + k, (float)f / (float)kMeterSteps);
            notifyHostParameterChanged(km1 + k);
        }
    }

    void startClean(float rate)
    {
        sr_ = rate;
        engine_.reset(); fx_.clear(sr_); ccMap_.reset();
        hands_ = Hands(); bend_ = wheelTo_ = pressTo_ = 0; level_ = levelSm_ = 1; hold_ = false;
        quiet_ = (int)(2.0f * sr_); liveClock_ = 0; tellFrom_ = kTells;
        for (int& f : shown_) f = -1;
        for (int h = 0; h < 16; ++h) engine_.drawn.set(h, 0.01f * get(kh1 + h));
        engine_.drawn.jump();
        bufPos_ = TICK; silent_ = 1 << 28; stale_ = true;
    }

    void makeTick()
    {
        const float k = std::min(1.0f, ctl_.dt / 0.006f);              // bend and wheel arrive in steps of 1/127
        hands_.bend += (bend_ * std::floor(get(kbend) + 0.5f) - hands_.bend) * k;
        hands_.wheel += (wheelTo_ - hands_.wheel) * k;
        hands_.press += (pressTo_ - hands_.press) * k;
        if (++drawClock_ >= 8) { drawClock_ = 0; engine_.drawn.step(); }
        const bool busy = engine_.busy();
        engine_.tick(ctl_, hands_, bufL_, bufR_);
        const float dl = (level_ - levelSm_) * k / (float)TICK;
        for (int i = 0; i < TICK; ++i) { levelSm_ += dl; bufL_[i] *= levelSm_; bufR_[i] *= levelSm_; }
        fx_.process(bufL_, bufR_, out_);
        float pk = 0.0f;
        bool bad = false;
        for (int i = 0; i < TICK; ++i)
        {
            bad = bad || !(std::fabs(bufL_[i]) < 4.0f) || !(std::fabs(bufR_[i]) < 4.0f);
            pk = std::max(pk, std::max(std::fabs(bufL_[i]), std::fabs(bufR_[i])));
        }
        if (bad)                                                       // cannot happen; if it ever does, silence instead of noise
        {
            engine_.reset(); fx_.clear(sr_);
            for (int i = 0; i < TICK; ++i) bufL_[i] = bufR_[i] = 0.0f;
        }
        if (busy || pk > 1e-6f) silent_ = 0; else silent_ += TICK;
    }

public:
    Digitz() : mpc::Plugin(makeInfo())
    {
        std::vector<float> base;
        for (int i = 0; i < Count; ++i)
        {
            mpc::Param d = descriptor(i);
            if (i >= kSound) d.automatable = false;
            addParam(d);
            base.push_back(d.def);
        }
        for (const Program& pr : kPrograms)
        {
            std::vector<float> v = base;
            for (int j = 0; j < pr.count; ++j) v[(size_t)pr.set[j].id] = pr.set[j].v;
            addProgram(pr.name, v);
        }
    }

    bool formatValue(int i, float v, std::string& out) override
    {
        if (i >= kSound && i < Count) { out.clear(); return true; }
        if (i < 0 || i >= kSound) return false;
        char b[24];
        const int machine = (int)(get(kmachine) + 0.5f);
        if ((i == kf1cut || i == kf2cut) && machine == mEight) { out = "None"; return true; }
        if ((i == kf1res || i == kf2res) && (machine == mEight || machine == mStation)) { out = "None"; return true; }
        if (i == ksplit)
        {
            static const char* const n[12] = {"C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"};
            const int k = std::min(127, std::max(0, (int)(v + 0.5f)));
            std::snprintf(b, sizeof b, "%s%d", n[k % 12], k / 12 - 2);
            out = b; return true;
        }
        if (i == kx1time || i == kx2time)
        {
            const int type = (int)(get(i == kx1time ? kx1type : kx2type) + 0.5f);
            const float x = fxTime(type, 0.01f * v);
            if (type == fxOff) { out = "-"; return true; }
            if (type == fxEcho || type == fxCross) { out = kDivision[divisionOf(0.01f * v)]; return true; }
            if (type <= fxPlate) std::snprintf(b, sizeof b, x < 9.95f ? "%.1f s" : "%.0f s", (double)x);
            else if (type == fxGated) std::snprintf(b, sizeof b, "%.0f ms", (double)(1000 * x));
            else std::snprintf(b, sizeof b, x < 9.995f ? "%.2f Hz" : x < 999.5f ? "%.0f Hz" : "%.1f k", (double)(x < 999.5f ? x : x * 0.001f));
            out = b; return true;
        }
        const char* u = kUnit[i];
        if (i == kccount) { std::snprintf(b, sizeof b, "%.0f x", (double)v); out = b; return true; }
        if (i == kbalpair || i == kbalin)
        {
            const float r = std::floor(v + 0.5f);
            if (r == 0) out = "Even";
            else { std::snprintf(b, sizeof b, "%s %.0f", i == kbalpair ? (r < 0 ? "1+2" : "3+4") : (r < 0 ? "1, 3" : "2, 4"), (double)std::fabs(r)); out = b; }
            return true;
        }
        const bool centred = param(i).min < 0 && u[0] != 'd';
        if (!u[0])
        {
            if (!centred || param(i).kind == mpc::Param::Kind::Choice) return false;
            const float r = std::floor(v + 0.5f);
            if ((i - ks1pan) % kPerSource == 0 && i >= ks1pan && i <= ks4pan)
            {
                if (r == 0) out = "Center"; else { std::snprintf(b, sizeof b, "%s %.0f", r < 0 ? "L" : "R", (double)std::fabs(r)); out = b; }
                return true;
            }
            std::snprintf(b, sizeof b, r > 0 ? "+%.0f" : "%.0f", (double)(r == 0 ? 0.0f : r));
            out = b; return true;
        }
        if (u[0] == 'm')
        {
            const float lo = param(i).min;
            if (lo < 1.5f && v < 1.05f)
            {
                const bool attack = i == kf1atk || i == kf2atk || ((i - ks1atk) % kPerSource == 0 && i >= ks1atk && i <= ks4atk);
                out = attack ? "1.0 ms" : "Off";
                if (i == kbtime) out = "1.0 ms";
                return true;
            }
            if (v < 9.95f) std::snprintf(b, sizeof b, "%.1f ms", (double)v);
            else if (v < 999.5f) std::snprintf(b, sizeof b, "%.0f ms", (double)v);
            else std::snprintf(b, sizeof b, "%.1f s", (double)(v * 0.001f));
        }
        else if (u[0] == 'H')
        {
            if (v < 9.995f) std::snprintf(b, sizeof b, "%.2f Hz", (double)v);
            else if (v < 999.5f) std::snprintf(b, sizeof b, "%.0f Hz", (double)v);
            else std::snprintf(b, sizeof b, "%.1f k", (double)(v * 0.001f));
        }
        else if (u[0] == '%') std::snprintf(b, sizeof b, centred && v >= 0.5f ? "+%.0f %%" : "%.0f %%", (double)(std::fabs(v) < 0.5f ? 0.0f : v));
        else if (u[0] == 'd')
        {
            if (i == kvolume && v <= -39.95f) { out = "Off"; return true; }
            if (std::fabs(v) < 0.05f) v = 0;
            std::snprintf(b, sizeof b, v > 0 ? "+%.1f dB" : "%.1f dB", (double)v);
        }
        else
        {
            const bool fine = i == kbstart || i == kbend2;
            if (std::fabs(v) < (fine ? 0.05f : 0.5f)) v = 0;
            std::snprintf(b, sizeof b, fine ? (v > 0 ? "+%.1f %s" : "%.1f %s") : (centred && v > 0 ? "+%.0f %s" : "%.0f %s"), (double)v, u);
        }
        out = b;
        return true;
    }

    void prepare(double, int) override { reset(); }
    void reset() override { clearReq_.store(true, std::memory_order_release); }

    void process(mpc::ProcessContext& ctx) override
    {
        if (ctx.numOutputs < 1 || ctx.numFrames <= 0) return;
        Patch p;
        for (int i = 0; i < Count; ++i) { const float x = get(i); p[(size_t)i] = std::isfinite(x) ? x : param(i).def; }
        for (int i = kSound; i < Count; ++i) p[(size_t)i] = 0.0f;      // our own meters are no reason to work anything out
        const float rate = (ctx.sampleRate >= 16000.0 && ctx.sampleRate <= 192000.0) ? (float)ctx.sampleRate : 44100.0f;
        if (clearReq_.exchange(false, std::memory_order_acq_rel) || sr_ != rate) startClean(rate);

        const float hostBpm = (float)ctx.transport.bpm;
        const float bpm = (ctx.transport.tempoValid && hostBpm >= 20.0f && hostBpm <= 400.0f) ? hostBpm : 120.0f;
        if (stale_ || bpm != lastBpm_ || std::memcmp(&p, &last_, sizeof p) != 0)
        {
            if (!stale_ && (p[kmachine] != last_[kmachine] || p[kx1type] != last_[kx1type] || p[kx2type] != last_[kx2type])) tellFrom_ = 0;
            derive(p, ctl_, out_, sr_, bpm);
            for (int h = 0; h < 16; ++h) engine_.drawn.set(h, 0.01f * p[(size_t)(kh1 + h)]);
            last_ = p; lastBpm_ = bpm; stale_ = false;
        }
        if (ctx.transport.playing && ctx.transport.ppqValid) engine_.lockLfo(ctx.transport.ppqPos, ctl_);

        int ev = 0;
        for (int done = 0; done < ctx.numFrames;)
        {
            if (bufPos_ >= TICK)
            {
                while (ev < ctx.numMidiEvents && ctx.midi[ev].sampleOffset <= done) handleMidi(ctx.midi[ev++]);
                if (silent_ < (int)(6.0f * sr_)) makeTick();
                else for (int i = 0; i < TICK; ++i) bufL_[i] = bufR_[i] = 0.0f;
                bufPos_ = 0;
            }
            const int n = std::min(TICK - bufPos_, ctx.numFrames - done);
            for (int i = 0; i < n; ++i)
            {
                ctx.outputs[0][done + i] = bufL_[bufPos_ + i];
                if (ctx.numOutputs > 1) ctx.outputs[1][done + i] = bufR_[bufPos_ + i];
            }
            bufPos_ += n; done += n;
        }
        while (ev < ctx.numMidiEvents) handleMidi(ctx.midi[ev++]);
        ccMap_.flush(*this);
        lamps(ctx.numFrames);
    }
};

GC_PLUGIN_ENTRY(Digitz)
