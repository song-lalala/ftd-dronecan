//
// CAN simulation model
//
// Modeling scope:
//  - Bus: non-preemptive priority arbitration at idle boundaries (result equivalent to real CAN bitwise arbitration)
//  - CAN 2.0B / CAN FD (arbitration 1M, data 5M) frame time - conservative approximation constants (documented)
//  - Errors: iid BER / Gilbert-Elliott two-state bursts, frame-level corruption + error-frame overhead + automatic retransmission
//  - last-bit error injection: only some receivers accept (inconsistency) -> reproduces IMD with retransmission, IMO when retransmission is impossible
//  - Complete channel loss interval (downStart~downEnd): both delivery and retransmission are void
//  - [2026-09-22] Common-cause failure: adds a GE process shared by both buses
//    to model correlated failures across channels. cmBeta = beta-factor from reliability engineering,
//    the fraction of bad-state error intensity due to the common cause. cmBeta=0 is fully identical
//    to the original model (the common process is not created, so no random numbers are consumed); cmBeta=1
//    makes the two channels fully dependent on a single error process.
//
#include <omnetpp.h>
#include <map>
#include <string>
#include <cmath>
#include "CanFrame_m.h"

using namespace omnetpp;

// ---- Common-cause GE process: single state shared by all buses in the network ----
// One process executes one run, so file-static storage is sufficient. The bus with cmDriver=true
// drives it (using its local RNG 1 = global stream 2); the others only read the state.
static bool  g_cmBad    = false;
static bool  g_cmActive = false;

class CanBus : public cSimpleModule
{
    struct Pending { CanFrame *frm; int srcGate; };
    std::multimap<int, Pending> q;   // key = canId (lower goes first)
    bool busy = false;
    CanFrame *cur = nullptr;
    int curSrc = -1;
    cMessage *endEvt = nullptr, *recEvt = nullptr, *geEvt = nullptr, *cmEvt = nullptr;

    double bitrate = 1e6, dataBitrate = 5e6;
    bool fd = false;
    std::string errModel;
    double ber = 0;
    double geTauG = 1, geTauB = 0.05, geBerG = 0, geBerB = 0;
    bool geBad = false;
    bool retransmit = true;
    int errorFrameBits = 20;
    long lastBitEvery = 0;
    bool lastBitNoRetx = false;
    int lastBitMissGate = -1;
    simtime_t downStart, downEnd;
    double cmBeta = 0, cmTauG = 1, cmTauB = 0.05, cmDuty = 0;   // common-cause outage
    bool cmDriver = false;

    // counters
    long txCount = 0, deliveredFrames = 0, frameErrors = 0, retx = 0, lastBitEvents = 0, droppedDown = 0;
    long droppedDeadline = 0;        // frames discarded before transmission start because the transmit deadline was exceeded
    double deliveredBits = 0;

  protected:
    virtual void initialize() override
    {
        bitrate = par("bitrate").doubleValue();
        dataBitrate = par("dataBitrate").doubleValue();
        fd = std::string(par("mode").stdstringValue()) == "fd";
        errModel = par("errorModel").stdstringValue();
        ber = par("ber").doubleValue();
        geTauG = par("geTauG").doubleValue();
        geTauB = par("geTauB").doubleValue();
        geBerG = par("geBerG").doubleValue();
        geBerB = par("geBerB").doubleValue();
        retransmit = par("retransmit").boolValue();
        errorFrameBits = par("errorFrameBits").intValue();
        lastBitEvery = par("lastBitEvery").intValue();
        lastBitNoRetx = par("lastBitNoRetx").boolValue();
        lastBitMissGate = par("lastBitMissGate").intValue();
        downStart = par("downStart").doubleValue();
        downEnd = par("downEnd").doubleValue();
        cmBeta = par("cmBeta").doubleValue();
        cmTauG = par("cmTauG").doubleValue();
        cmTauB = par("cmTauB").doubleValue();
        cmDriver = par("cmDriver").boolValue();
        endEvt = new cMessage("endTx");
        recEvt = new cMessage("errRecovery");
        if (errModel == "ge") {
            geEvt = new cMessage("geFlip");
            scheduleAt(simTime() + exponential(geTauG), geEvt);
        }
        // Common-cause process: created only when beta>0 (with beta=0, zero random numbers consumed, original results preserved).
        // The driving bus uses local RNG 1 (global stream 2) so the per-channel independent streams are untouched.
        if ((errModel == "ge" || errModel == "iid") && cmBeta > 0 && cmDriver) {
            double duty = cmBeta * marginalFrameLoss();
            if (duty > 0 && duty < 1) {
                cmTauG = cmTauB * (1.0 - duty) / duty;   // inverted from duty = tauB/(tauG+tauB)
                g_cmBad = false;
                g_cmActive = true;
                cmEvt = new cMessage("cmFlip");
                scheduleAt(simTime() + exponential(cmTauG, 1), cmEvt);
                cmDuty = duty;   // recorded as a scalar in finish()
            }
        }
    }

    double wireBits(CanFrame *f)   // total bits for error probability and accounting (conservative approximation)
    {
        return fd ? (50.0 + 8.0 * f->getPayloadB() + 45.0)
                  : (80.0 + 10.0 * f->getPayloadB());
    }

    simtime_t txTime(CanFrame *f)
    {
        if (fd) return 50.0 / bitrate + (8.0 * f->getPayloadB() + 45.0) / dataBitrate;
        return (80.0 + 10.0 * f->getPayloadB()) / bitrate;
    }

    // ---- beta-factor common-cause model ----
    // Sharing the error intensity (BER) alone produces almost no correlation. Even if the intensity is shared,
    // when the per-frame coin flips are independent, P(both fail) = E[p(t)^2], and for small p
    // this is nearly equal to E[p]^2 (confirmed by measurement: no change at beta=0.02).
    // Therefore the common cause is modeled as a 'shared outage that corrupts frames on both buses simultaneously'.
    //
    //   P(one channel lost)      = d_cm + (1-d_cm) p_ind  =  p_f     (marginal preserved)
    //   P(both channels lost)    = d_cm + (1-d_cm) p_ind^2
    //   where d_cm = beta x p_f, p_ind ~= (1-beta) p_f
    //   => P(both) ~= beta p_f + ((1-beta) p_f)^2   [standard beta-factor formula]
    //
    // The shared outage dwell (cmTauB) is set much longer than the inter-channel skew (default 1ms) so that both
    // copies of the same transfer see the same state; the Good dwell is inverted so that duty equals beta x p_f.
    // With beta=0 the shared process is not created, so the model is bit-identical to the original.

    // marginal loss probability of a nominal 160-bit frame
    double marginalFrameLoss()
    {
        if (errModel == "ge") {
            double d = geTauB / (geTauG + geTauB);
            return d * (1.0 - std::pow(1.0 - geBerB, 160.0))
                 + (1.0 - d) * (1.0 - std::pow(1.0 - geBerG, 160.0));
        }
        return 1.0 - std::pow(1.0 - ber, 160.0);
    }

    // Returns only the independent component (the common outage is decided separately in handleMessage).
    double curBer()
    {
        double base = (errModel == "ge") ? (geBad ? geBerB : geBerG) : ber;
        return base * (1.0 - cmBeta);
    }

    void startNext()
    {
        // Transmit deadline (2026-09-27): a frame past its transmit deadline is dropped without starting transmission. Queued frames
        // include those already in the controller mailbox, so this is a 'TX deadline including mailbox abort'.
        while (!q.empty()) {
            auto it = q.begin();
            CanFrame *c = it->second.frm;
            if (c->getTxDeadlineS() > 0 && simTime() - c->getCreationTime() > simtime_t(c->getTxDeadlineS())) {
                droppedDeadline++;
                delete c;
                q.erase(it);
                continue;
            }
            cur = c;
            curSrc = it->second.srcGate;
            q.erase(it);
            busy = true;
            scheduleAt(simTime() + txTime(cur), endEvt);
            return;
        }
        busy = false;
    }

    void deliverExcept(int skipGate)
    {
        for (int i = 0; i < gateSize("port"); i++)
            if (i != curSrc && i != skipGate)
                send(cur->dup(), "port$o", i);
    }

    void finishSlot(bool errOverhead)
    {
        if (errOverhead)
            scheduleAt(simTime() + (double)errorFrameBits / bitrate, recEvt);  // stay busy
        else {
            busy = false;
            if (!q.empty()) startNext();
        }
    }

    virtual void handleMessage(cMessage *msg) override
    {
        if (msg == geEvt) {
            geBad = !geBad;
            scheduleAt(simTime() + exponential(geBad ? geTauB : geTauG), geEvt);
            return;
        }
        if (msg == cmEvt) {
            g_cmBad = !g_cmBad;
            scheduleAt(simTime() + exponential(g_cmBad ? cmTauB : cmTauG, 1), cmEvt);
            return;
        }
        if (msg == recEvt) {
            busy = false;
            if (!q.empty()) startNext();
            return;
        }
        if (msg == endEvt) {
            bool down = (downEnd > downStart) && simTime() >= downStart && simTime() < downEnd;
            if (down) {   // complete channel loss: both delivery and retransmission void
                droppedDown++;
                delete cur; cur = nullptr;
                finishSlot(false);
                return;
            }
            txCount++;
            if (lastBitEvery > 0 && (txCount % lastBitEvery) == 0) {
                // last-bit error: only some receivers accept -> inconsistency. IMD if retransmission is possible, IMO otherwise.
                lastBitEvents++;
                frameErrors++;
                int miss = lastBitMissGate >= 0 ? lastBitMissGate : gateSize("port") - 1;
                deliverExcept(miss);
                if (retransmit && !lastBitNoRetx) {
                    retx++;
                    // retransmission goes to the head within the same priority (a real CAN controller retries the current frame before later frames)
                    q.emplace_hint(q.lower_bound(cur->getCanId()), cur->getCanId(), Pending{cur, curSrc});
                }
                else
                    delete cur;
                cur = nullptr;
                finishSlot(true);
                return;
            }
            // in a common-cause outage interval the frame is corrupted on both channels (checked before the independent per-channel draw).
            bool cmHit = (g_cmActive && g_cmBad && cmBeta > 0);
            double b = curBer();
            if (cmHit || (b > 0 && bernoulli(1.0 - std::pow(1.0 - b, wireBits(cur))))) {
                // ordinary frame error: all receivers discard + error-frame overhead + retransmission
                frameErrors++;
                if (retransmit) {
                    retx++;
                    q.emplace_hint(q.lower_bound(cur->getCanId()), cur->getCanId(), Pending{cur, curSrc});
                }
                else
                    delete cur;
                cur = nullptr;
                finishSlot(true);
                return;
            }
            // normal delivery
            deliveredFrames++;
            deliveredBits += wireBits(cur);
            deliverExcept(-1);
            delete cur; cur = nullptr;
            finishSlot(false);
            return;
        }
        // transfer request arrives from a node
        CanFrame *f = check_and_cast<CanFrame *>(msg);
        q.insert({f->getCanId(), Pending{f, f->getArrivalGate()->getIndex()}});
        if (!busy)
            startNext();
    }

    virtual void finish() override
    {
        if (simTime() > SIMTIME_ZERO)
            recordScalar("utilization", deliveredBits / (bitrate * simTime().dbl()));
        recordScalar("deliveredFrames", deliveredFrames);
        recordScalar("deliveredBits", deliveredBits);
        recordScalar("frameErrors", frameErrors);
        recordScalar("retx", retx);
        recordScalar("lastBitEvents", lastBitEvents);
        recordScalar("droppedDown", droppedDown);
        if (droppedDeadline > 0) recordScalar("droppedDeadline", droppedDeadline);
        if (frameErrors > 0)
            recordScalar("bitsPerError", (deliveredBits > 0 ? deliveredBits / frameErrors : 0));
        recordScalar("cmBeta", cmBeta);
        recordScalar("cmDuty", cmDuty);
        recordScalar("marginalFrameLoss", marginalFrameLoss());
    }

    virtual ~CanBus()
    {
        if (endEvt) cancelAndDelete(endEvt);
        if (recEvt) cancelAndDelete(recEvt);
        if (geEvt) cancelAndDelete(geEvt);
        if (cmEvt) cancelAndDelete(cmEvt);
        if (cur) delete cur;
        for (auto &kv : q) delete kv.second.frm;
    }
};

Define_Module(CanBus);

//
// Single-port demo node (for TwoNode/ThreeNodeArb configurations)
//
class CanApp : public cSimpleModule
{
    cMessage *timer = nullptr;
    long sent = 0, rcvd = 0, watched = 0;
    int watchId = -1;
    cStdDev lat;
    simsignal_t latSig;

  protected:
    virtual void initialize() override
    {
        latSig = registerSignal("e2eLatency");
        watchId = par("watchId").intValue();
        if (par("sender").boolValue()) {
            timer = new cMessage("gen");
            scheduleAt(simTime() + par("startTime").doubleValue(), timer);
        }
    }

    virtual void handleMessage(cMessage *msg) override
    {
        if (msg == timer) {
            CanFrame *f = new CanFrame("frm");
            f->setCanId(par("canId").intValue());
            f->setPayloadB(par("payloadB").intValue());
            f->setSrcNode(getId());
            f->setSeq(sent);
            send(f, "port$o");
            sent++;
            scheduleAt(simTime() + par("period").doubleValue(), timer);
        }
        else {
            CanFrame *f = check_and_cast<CanFrame *>(msg);
            rcvd++;
            if (watchId < 0 || f->getCanId() == watchId) {
                simtime_t d = simTime() - f->getCreationTime();
                emit(latSig, d);
                lat.collect(d.dbl());
                watched++;
            }
            delete f;
        }
    }

    virtual void finish() override
    {
        recordScalar("sent", sent);
        recordScalar("rcvd", rcvd);
        recordScalar("watched", watched);
        if (watched > 0) {
            recordScalar("latMean_us", lat.getMean() * 1e6);
            recordScalar("latMin_us", lat.getMin() * 1e6);
            recordScalar("latMax_us", lat.getMax() * 1e6);
        }
    }

    virtual ~CanApp() { if (timer) cancelAndDelete(timer); }
};

Define_Module(CanApp);

//
// FTD-CAN node: dual-channel replicated transmission + duplicate-elimination 'policy' + deadline-miss counting
//
// [Layer separation principle - redesigned 2026-07-19]
//  * The frame seq field is used only as "simulator instrumentation ground truth" - zero transmission overhead.
//  * The protocol's duplicate-elimination logic uses only information available to dedupPolicy:
//     - "none"       : no duplicate elimination (B1 = PX4-style parallel)
//     - "time"       : original FTD-CAN - uses only (CAN ID, reception-time window). Zero overhead, 100% standard CAN compatible.
//                      Limitation (condition (22)): if retransmission storms make inter-channel skew > window, duplicates are delivered; if the next-period message
//                      arrives within the window it is falsely suppressed - both cases are 'measured' (not hidden).
//     - "transferId" : FTD-CAN-U - time + equality check of the 5-bit transfer-ID in the DroneCAN tail byte (reuses an existing field,
//                      0 bit extra overhead). Wraparound needs no special handling since it is an equality check.
//     - "ideal"      : monotone filter on unbounded sequence numbers - upper-bound reference, not transmittable in practice (performance bound).
//
class FtdCanApp : public cSimpleModule
{
    struct ChanAsm { long seq = -1; int next = -1; };  // per-channel multi-frame reassembly state (next=-1: idle/corrupted)
    struct FlowAgg {                                   // per-canId aggregate (for the all-flow injection report)
        long uniq = 0, dup = 0, supOk = 0, supFalse = 0, dMiss = 0, ooo = 0;
        double latMax = 0;
        double ageMax = 0;           // rev2: max over all completed copies of (completion time - emission time) = measured L_max of Theorem 1
    };
    struct KeyState {
        bool hasDeliver = false;
        simtime_t lastDeliverT;      // last 'application delivery' time (suppression does not update it - original FTD-CAN semantics)
        int lastTid = -1;            // 5-bit transfer-ID of the last delivery
        long maxDelivered = -1;      // for the ideal policy
        // rev2: DroneCAN Sec. 4.1 dual-interface reception state (spec / specAdaptive)
        bool specInit = false;
        int specIface = 0, specTid = 0;
        simtime_t specTs;
        double ivMs = 1000.0;        // libuavcan transfer-interval EWMA initial value [ms]
        // rev2: tidSet - last delivery time per TID (32 slots). Suppress if the same TID was delivered within H
        simtime_t tidT[32];
        bool tidSeen[32] = {false};
        // Frame-level standard receiver state (same meaning as libuavcan TransferReceiver)
        bool fInit = false;
        int fIface = 0, fTid = 0, fNext = 0;     // fTid = tid_ (transfer in progress or next expected), fNext = next expected frame index
        simtime_t fThisTs, fPrevTs;              // this_transfer_ts_, prev_transfer_ts_
        bool fPrevSet = false;
        std::set<long> truth;        // ground truth: set of seq delivered to the application so far (instrumentation only)
        std::map<long, simtime_t> firstArr;  // instrumentation: first 'transfer completion' time per seq (for skew measurement)
        ChanAsm casm[2];             // channel 0/1 reassembly
    };

    cMessage *timer = nullptr;
    long sent = 0;
    long deliveredToApp = 0;         // total delivered to the application by the protocol
    long uniqueDelivered = 0;        // of which new per ground truth
    long dupDelivered = 0;           // of which duplicates per ground truth (= duplicates actually seen by the application)
    long suppressedOk = 0;           // duplicates correctly suppressed
    long suppressedFalse = 0;        // new messages wrongly suppressed (= loss caused by the policy)
    long staleDropped = 0;           // stale frames discarded by the ideal policy
    long oooDelivered = 0;           // rev2: copies delivered after a newer instance was already delivered (out of order)
    long deadlineMiss = 0;
    long skewOverW22 = 0;            // number of times the observed skew exceeded the maximum compliant window of (22)
    long chanTransferAborted = 0;    // channel-level transfer aborts (reassembly failed due to missing frames) - source of transfer-level loss amplification
    bool dualSend = true;
    int policy = 1;                  // 0 none / 1 time / 2 transferId / 3 ideal / 4 tidH / 5 tidFwd / 6 spec / 7 specAdaptive / 9 specAdaptiveExact / 10 specFrame / 11 specAdaptiveFrame
    double txDeadlinePeriods = 0;
    simtime_t window, deadline, w22max, ifaceSwitchDelay, tidTimeout;
    double horizonPeriods = 8;
    cStdDev lat, skew;               // skew: delay from first arrival -> later copy arrival (measured counterpart of Eq. (19)(20))
    simsignal_t latSig;
    std::map<std::pair<long,int>, KeyState> ks;   // key = (srcNode, canId)
    std::map<int, FlowAgg> flowAgg;               // per-canId aggregate

  protected:
    virtual void initialize() override
    {
        latSig = registerSignal("e2eLatency");
        std::string p = par("dedupPolicy").stdstringValue();
        policy = (p == "none") ? 0 : (p == "time") ? 1 : (p == "transferId") ? 2
               : (p == "ideal") ? 3 : (p == "tidH") ? 4 : (p == "tidFwd") ? 5
               : (p == "spec") ? 6 : (p == "specAdaptive") ? 7 : (p == "tidSet") ? 8
               : (p == "specAdaptiveExact") ? 9 : (p == "specFrame") ? 10
               : (p == "specAdaptiveFrame") ? 11 : -1;
        if (policy < 0) throw cRuntimeError("unknown dedupPolicy '%s'", p.c_str());
        ifaceSwitchDelay = par("ifaceSwitchDelay").doubleValue();
        tidTimeout = par("tidTimeout").doubleValue();
        horizonPeriods = par("horizonPeriods").doubleValue();
        txDeadlinePeriods = par("txDeadlinePeriods").doubleValue();
        dualSend = par("dualSend").boolValue();
        window = par("dedupWindow").doubleValue();
        deadline = par("deadline").doubleValue();
        w22max = par("w22max").doubleValue();
        if (par("sender").boolValue()) {
            timer = new cMessage("gen");
            scheduleAt(simTime() + par("startTime").doubleValue(), timer);
        }
    }

    virtual void handleMessage(cMessage *msg) override
    {
        if (msg == timer) {
            int nfr = par("framesPerTransfer").intValue();
            for (int k = 0; k < nfr; k++) {
                CanFrame *f = new CanFrame("frm");
                f->setCanId(par("canId").intValue());
                f->setPayloadB(par("payloadB").intValue());
                f->setSrcNode(getId());
                f->setSeq(sent);
                f->setFrameIdx(k);
                f->setFramesTotal(nfr);
                f->setDeadlineS(deadline.dbl());
                f->setWindowS(window.dbl());
                f->setHorizonS(window > SIMTIME_ZERO ? horizonPeriods * par("period").doubleValue() : 0.0);
                // Transmit deadline only for flows with a deadline (flows without one, such as F12 logs and F13 services, are not dropped)
                f->setTxDeadlineS((txDeadlinePeriods > 0 && deadline > SIMTIME_ZERO)
                                  ? txDeadlinePeriods * par("period").doubleValue() : 0.0);
                f->setChannel(0);
                if (dualSend) {
                    CanFrame *g = f->dup();
                    g->setChannel(1);
                    send(g, "portB$o");
                }
                send(f, "portA$o");
            }
            sent++;
            scheduleAt(simTime() + par("period").doubleValue(), timer);
        }
        else {
            CanFrame *f = check_and_cast<CanFrame *>(msg);
            auto &s = ks[std::make_pair(f->getSrcNode(), f->getCanId())];

            // Frame-level DroneCAN Sec. 4.1 receiver (2026-09-27). Port of libuavcan TransferReceiver::addFrame.
            //   One reassembly state per key; frames not from the current interface are discarded in validate.
            //   Applied only to replicated flows (windowS > 0) - non-replicated flows arrive on one channel only, same as the path below.
            bool frameLvl = (policy == 10 || policy == 11) && f->getWindowS() > 0;
            if (frameLvl) {
                simtime_t now = simTime();
                int chan = f->getChannel() ? 1 : 0;
                int tidF = (int)(f->getSeq() & 31);
                bool first = f->getFrameIdx() == 0;
                simtime_t tsw = (policy == 10) ? ifaceSwitchDelay : simtime_t(s.ivMs * 1e-3);
                bool notInit = !s.fInit;
                bool timedOut = s.fInit && (now - s.fThisTs) > tidTimeout;
                bool sameIface = s.fInit && chan == s.fIface;
                bool nonWrapped = ((tidF - s.fTid) & 31) < 16;          // tid_.computeForwardDistance(frame tid) < Half
                bool notPrevious = ((s.fTid - tidF) & 31) > 1;          // frame tid.computeForwardDistance(tid_) > 1
                bool switchAllowed = s.fInit && (now - s.fThisTs) > tsw;
                bool restart = notInit || timedOut || (sameIface && first && notPrevious)
                               || (switchAllowed && first && nonWrapped);
                if (restart) {
                    if (s.fNext > 0) chanTransferAborted++;
                    s.fInit = true; s.fIface = chan; s.fTid = tidF; s.fNext = 0;
                    if (!first) { s.fTid = (tidF + 1) & 31; delete f; return; }
                }
                // validate(): interface, TID, toggle (frame order)
                if (chan != s.fIface || tidF != s.fTid || f->getFrameIdx() != s.fNext) {
                    delete f; return;                                   // ignore (libuavcan: ResultNotComplete)
                }
                if (first) s.fThisTs = now;
                s.fNext++;
                if (s.fNext != f->getFramesTotal()) { delete f; return; }
                // transfer complete: updateTransferTimings() + prepareForNextTransfer()
                if (s.fPrevSet && s.fThisTs >= s.fPrevTs && policy == 11) {
                    long long sample = (long long)((s.fThisTs - s.fPrevTs).inUnit(SIMTIME_US) / 1000);
                    if (sample > 65535) sample = 65535;
                    if (sample < 1) sample = 1;
                    s.ivMs = (double)(((long long)s.ivMs * 7 + sample) / 8);
                }
                s.fPrevTs = s.fThisTs; s.fPrevSet = true;
                s.fTid = (s.fTid + 1) & 31;
                s.fNext = 0;
                // to the common path below: skip per-channel reassembly and deliver without a suppression check (no 10/11 in the switch)
            }
            // multi-frame: per-channel sequential reassembly - go to the dedup stage only on transfer completion (DroneCAN transfer semantics)
            if (f->getFramesTotal() > 1 && !frameLvl) {
                auto &a = s.casm[f->getChannel() ? 1 : 0];
                if (f->getSeq() != a.seq) {
                    if (a.next > 0) chanTransferAborted++;          // in-progress transfer ended incomplete
                    a.seq = f->getSeq();
                    a.next = (f->getFrameIdx() == 0) ? 1 : -1;      // starting mid-transfer = missing frames -> corrupted
                    if (a.next == -1) chanTransferAborted++;
                }
                else if (a.next >= 0 && f->getFrameIdx() == a.next)
                    a.next++;
                else if (a.next >= 0) {                             // later frame arrived after a missing frame
                    chanTransferAborted++;
                    a.next = -1;
                }
                if (a.next != f->getFramesTotal()) { delete f; return; }
                a.next = -1;                                        // transfer complete -> proceed to the dedup stage below
            }
            long seq = f->getSeq();
            int tid = (int)(seq & 31);                      // corresponds to the DroneCAN 5-bit transfer-ID
            bool truthDup = s.truth.count(seq) > 0;         // ground truth (unknown to the protocol)
            // per-flow settings: windowS is always stamped by the sender (its own dedupWindow parameter).
            // windowS <= 0 = "non-replicated flow (NONE/SC)" -> not subject to dedup (fix for the F14 false-suppression bug, 07-20)
            bool dedupActive = f->getWindowS() > 0;
            simtime_t effDeadline = f->getDeadlineS() > 0 ? simtime_t(f->getDeadlineS()) : deadline;
            bool inWindow = dedupActive && s.hasDeliver && (simTime() - s.lastDeliverT) <= simtime_t(f->getWindowS());

            // instrumentation: delay of later copies vs. first arrival of the same seq = measured quantity that Eq. (19)(20) must cover
            auto fa = s.firstArr.find(seq);
            if (fa == s.firstArr.end())
                s.firstArr[seq] = simTime();
            else {
                simtime_t sk = simTime() - fa->second;
                skew.collect(sk.dbl());
                if (w22max > SIMTIME_ZERO && sk > w22max)
                    skewOverW22++;
            }

            bool suppress = false, stale = false;
            // 5-bit forward distance: how many slots b is ahead of a (mod 32)
            auto fwd = [](int a, int b) { return (b - a) & 31; };
            bool inH = dedupActive && s.hasDeliver && (simTime() - s.lastDeliverT) <= simtime_t(f->getHorizonS());
            int chan = f->getChannel() ? 1 : 0;
            switch (policy) {
                case 0: break;                                              // none
                case 1: suppress = inWindow; break;                         // time (original)
                case 2: suppress = inWindow && tid == s.lastTid; break;     // transferId (FTD-CAN-U)
                case 3:                                                     // ideal
                    if (s.maxDelivered >= 0 && seq < s.maxDelivered) stale = true;
                    else suppress = (seq == s.maxDelivered && inWindow);
                    break;
                case 4: suppress = inH && tid == s.lastTid; break;          // tidH: horizon H instead of the window gate
                case 5: {                                                   // tidFwd: reject if same or behind within H
                    int d = fwd(s.lastTid, tid);
                    suppress = inH && (d == 0 || d >= 16);
                    break;
                }
                case 8:                                                     // tidSet: was this TID delivered within H?
                    suppress = dedupActive && s.tidSeen[tid]
                               && (simTime() - s.tidT[tid]) <= simtime_t(f->getHorizonS());
                    break;
                case 6: case 7: case 9: {                                   // DroneCAN Sec. 4.1 (transfer-level abstraction)
                    if (!dedupActive) break;                                // non-replicated flows behave as a single interface
                    simtime_t now = simTime();
                    simtime_t tsw = (policy == 6) ? ifaceSwitchDelay : simtime_t(s.ivMs * 1e-3);
                    bool accept;
                    if (!s.specInit || now - s.specTs > tidTimeout)
                        accept = true;                                      // uninitialized or TID timeout
                    else if (chan == s.specIface)
                        accept = (tid != s.specTid);                        // same interface: same TID is a duplicate
                    else {
                        int d = fwd(s.specTid, tid);                        // other interface: switch allowed + non-wrapped TID
                        accept = (now - s.specTs > tsw) && d >= 1 && d < 16;
                    }
                    if (accept) {
                        if (policy == 7 && s.specInit) {
                            // As in libuavcan (uc_transfer_receiver.cpp updateTransferTimings):
                            // toMSec() truncation (usec/1000), sample clamped to [1, 65535] ms, uint16 integer EWMA (7*old+new)/8.
                            // With a 2.5 ms period the sample truncates to 2 ms, so the switch delay converges to 2 ms.
                            long long sample = (long long)((now - s.specTs).inUnit(SIMTIME_US) / 1000);
                            if (sample > 65535) sample = 65535;
                            if (sample < 1) sample = 1;
                            s.ivMs = (double)(((long long)s.ivMs * 7 + sample) / 8);
                        }
                        else if (policy == 9 && s.specInit) {               // floating-point EWMA (rev2 implementation, for sensitivity comparison)
                            double iv = (now - s.specTs).dbl() * 1e3;
                            s.ivMs = std::min(65535.0, std::max(1.0, (s.ivMs * 7.0 + iv) / 8.0));
                        }
                        s.specInit = true; s.specIface = chan; s.specTid = tid; s.specTs = now;
                    }
                    suppress = !accept;
                    break;
                }
            }

            auto &agg = flowAgg[f->getCanId()];
            {
                double age = (simTime() - f->getCreationTime()).dbl();
                if (age > agg.ageMax) agg.ageMax = age;
            }
            if (stale)
                staleDropped++;
            else if (suppress) {
                if (truthDup) { suppressedOk++; agg.supOk++; }
                else { suppressedFalse++; agg.supFalse++; } // new message falsely suppressed - measures the original's 'next-period confusion'
            }
            else {
                deliveredToApp++;
                if (s.maxDelivered >= 0 && seq < s.maxDelivered) {  // newer instance already delivered = out of order
                    oooDelivered++;
                    agg.ooo++;
                }
                if (truthDup) {
                    dupDelivered++;                         // duplicate seen by the application (IMD-like)
                    agg.dup++;
                }
                else {
                    uniqueDelivered++;
                    agg.uniq++;
                    s.truth.insert(seq);
                    if (seq > s.maxDelivered) s.maxDelivered = seq;
                    simtime_t d = simTime() - f->getCreationTime();
                    emit(latSig, d);
                    lat.collect(d.dbl());
                    if (d.dbl() > agg.latMax) agg.latMax = d.dbl();
                    if (effDeadline > SIMTIME_ZERO && d > effDeadline) {
                        deadlineMiss++;
                        agg.dMiss++;
                    }
                }
                s.lastDeliverT = simTime();
                s.lastTid = tid;
                s.tidT[tid] = simTime();
                s.tidSeen[tid] = true;
                s.hasDeliver = true;
            }
            delete f;
        }
    }

    virtual void finish() override
    {
        recordScalar("sent", sent);
        recordScalar("deliveredToApp", deliveredToApp);
        recordScalar("uniqueDelivered", uniqueDelivered);
        recordScalar("dupDelivered", dupDelivered);
        recordScalar("suppressedOk", suppressedOk);
        recordScalar("suppressedFalse", suppressedFalse);
        recordScalar("staleDropped", staleDropped);
        recordScalar("oooDelivered", oooDelivered);
        recordScalar("deadlineMiss", deadlineMiss);
        if (uniqueDelivered > 0) {
            recordScalar("latMean_us", lat.getMean() * 1e6);
            recordScalar("latMax_us", lat.getMax() * 1e6);
        }
        if (skew.getCount() > 0) {
            recordScalar("skewN", (double)skew.getCount());
            recordScalar("skewMean_us", skew.getMean() * 1e6);
            recordScalar("skewMax_us", skew.getMax() * 1e6);
            recordScalar("skewOverW22", skewOverW22);
        }
        recordScalar("chanTransferAborted", chanTransferAborted);
        for (auto &kv : flowAgg) {                // per-canId aggregate (all-flow report)
            std::string p = "f" + std::to_string(kv.first) + "_";
            recordScalar((p + "uniq").c_str(), kv.second.uniq);
            recordScalar((p + "dup").c_str(), kv.second.dup);
            recordScalar((p + "supFalse").c_str(), kv.second.supFalse);
            recordScalar((p + "dMiss").c_str(), kv.second.dMiss);
            recordScalar((p + "ooo").c_str(), kv.second.ooo);
            recordScalar((p + "ageMax_us").c_str(), kv.second.ageMax * 1e6);
            recordScalar((p + "latMax_us").c_str(), kv.second.latMax * 1e6);
        }
    }

    virtual ~FtdCanApp() { if (timer) cancelAndDelete(timer); }
};

Define_Module(FtdCanApp);
