# -*- coding: utf-8 -*-
"""
uppaal_tid_gen v1.0 - E8: add the transfer-ID guard to the UPPAAL model

Background
  The earlier model (FTD-CAN v3.67) implements only the reception-time guard `dt <= W`.
  The main contribution of this work, the transfer-ID augmentation `dt <= W and TID = TID_last`,
  is not part of that model. Formal verification should show that false suppression of a legitimate
  transfer is impossible.

What it does
  Generalizes the suppression check of the existing model to
      suppress  <-  inWindow  and  ( USE_TID_GUARD ? (TID == lastTid) : true )
  It also adds a switch that releases the Eq. (2) envelope, so whether the two policies diverge
  outside the envelope can be compared with the same model and the same queries.

  In the original model the envelope (Eq. 2) is encoded by `isNextPeriodMsg()` of appP -
  the next period's original is released only "after the previous transfer ends && all receivers' windows are closed".
  ENFORCE_ENVELOPE=false removes only the latter condition, allowing "a new instance arrives while the
  window is still open" (= violation of p > 2W).

Four variants (2x2)
  M-A  time only + envelope enforced  -> 3 properties hold (reproduces the earlier result)
  M-B  TID       + envelope enforced  -> 3 properties hold (Theorem 1: safe even with wrap-around)
  M-C  time only + envelope released  -> Validity counterexample expected (message lost by false suppression)
  M-D  TID       + envelope released  -> 3 properties expected to hold (TID blocks false suppression)

  The TID domain is reduced instead of 5-bit (32). Theorem 1(a) generalizes, for domain size K, to
  "condition required for false suppression = p <= 2W/K", so the smaller K, the smaller the safety margin
  (margin 2x at K=2, 32x at K=32). The reduced model is therefore a **harder case** than reality, and
  if the properties hold here they also hold at K=32 (sound reduction direction).
  With MAX_MSG_NUM=3 and TID_DOMAIN=2, instances 0,1,2 get TIDs 0,1,0, so
  **wrap-around is actually reachable**.

Usage:
  python tools/uppaal_tid_gen.py --base <v3.67.xml> --out <dir>
"""
import argparse, io, os, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# --------------------------------------------------------------------------- injection 1: global declarations
GLOBAL_DECL = """
// ===== E8 (2026-09-22): transfer-ID guard =====
// Note: this declaration is an XML text node, so raw '&lt;' '&gt;' are not used even in comments.
// TID_DOMAIN : reduced transfer-ID domain. The real one is 2^5=32.
//   By the general form of Theorem 1(a) -- false suppression requires "p at most 2W/K" --
//   a smaller K means a smaller safety margin, so the reduced model is a harder case than reality (sound reduction).
// USE_TID_GUARD    : false = reception time only (earlier work FTD-CAN), true = TID augmentation (this work)
// ENFORCE_ENVELOPE : false = release the Eq. (2) condition "p greater than 2W" (observe behavior outside the envelope)
const int TID_DOMAIN = __TID_DOMAIN__;
const bool USE_TID_GUARD = __USE_TID__;
const bool ENFORCE_ENVELOPE = __ENFORCE_ENV__;

// ---- implementation that does not add state ----
// Keeping separate lastTid / hasDelivered grows the state vector by (TID bits + 1) per node,
// and even the 2-message model's state space inflates several-fold, making verification infeasible (measured: 51 GB at 65 min).
// But that information is already in the model - the current slot of the receive application buffer
// holds exactly 'the last transfer delivered in this window'.
//   hasDelivered(n)  ==  mrxApp[n][iMrxApp[n]].pending
//   lastTid(n)       ==  mrxApp[n][iMrxApp[n]].data % TID_DOMAIN
// When the window closes, iMrxApp advances to a new slot with pending=false,
// so the first arrival of a new window is already filtered by the first conjunct of the guard (inWindow). Behavior is identical.
int[0, MAX_MSG_NUM] lastDeliveredData(int[0, NUM_NODES] n){
    return mrxApp[n][iMrxApp[n]].data;
}
bool hasDeliveredIn(int[0, NUM_NODES] n){
    return mrxApp[n][iMrxApp[n]].pending;
}
__INSTR_DECL__
"""

# Instrumentation also adds no state in the same way - the ground-truth comparison is derived from mrxApp,
# and all that remains is a single monotonic 1-bit flag.
INSTR_DECL = """bool sawFalseSuppress = false;"""

# --------------------------------------------------------------------------- injection 2: rxRoutine
RX_ROUTINE_NEW = """void rxRoutine(){
    int[0, NUM_CH-1] thisCh = thisIntSrc-INT_RX0;
    int[0, NUM_CH-1] otherCh = (thisCh+1)%2;
    // capture the received frame contents before advancing the indices (E8).
    int[0, MAX_ID_NUM] rxId = frxCtrl[thisNode][iFrxCtrl[thisNode]].id;
    int[0, MAX_MSG_NUM] rxData = frxCtrl[thisNode][iFrxCtrl[thisNode]].data;
    bool inWindow = false;
    bool tidMatch = true;

    //common code
    frxCtrl[thisNode][iFrxCtrl[thisNode]].pending[thisCh] = false;

    //flow chart rx_cnt[x,fID]++
    rxCnt[thisNode][thisCh]++;
    inWindow = ((rxCnt[thisNode][thisCh]+rxCnt[thisNode][otherCh]) &gt; 1);

    // ===== E8: suppression guard =====
    //   time only (earlier work) : suppress &lt;- inWindow
    //   TID augmented (this work): suppress &lt;- inWindow and (TID == lastTid)
    if(USE_TID_GUARD){
        tidMatch = (hasDeliveredIn(thisNode) and
                    ((rxData % TID_DOMAIN) == (lastDeliveredData(thisNode) % TID_DOMAIN)));
    }

    if(inWindow and tidMatch){
__INSTR_SUP__        //replicate frame has received -- eliminate rx. frame
        if(rxCnt[thisNode][thisCh] == 1){
            frxDrv[thisNode][iFrxDrv[thisNode]].pending[thisCh] = true;
        }
    }
    else{
        // window is open but TID differs = a new instance that arrived outside the envelope.
        // close the reception window of the previous instance and advance the buffer indices (same effect as rx timeout).
        if(inWindow){
            rxCnt[thisNode][0] = 0;
            rxCnt[thisNode][1] = 0;
            if((iMrxApp[thisNode]+1) &lt; MAX_MSG_NUM){
                iMrxApp[thisNode]++;
                iFrxDrv[thisNode]++;
                iFrxCtrl[thisNode]++;
            }
            rxCnt[thisNode][thisCh] = 1;
        }
        // rx_tmr activate
        rxTmrActivated[thisNode] = true;

        //notice message rx
        frxDrv[thisNode][iFrxDrv[thisNode]].id = rxId;
        frxDrv[thisNode][iFrxDrv[thisNode]].data = rxData;
        frxDrv[thisNode][iFrxDrv[thisNode]].pending[thisCh] = true;
        // save the frm info to app buffer
        mrxApp[thisNode][iMrxApp[thisNode]].id = rxId;
        mrxApp[thisNode][iMrxApp[thisNode]].data = rxData;
        mrxApp[thisNode][iMrxApp[thisNode]].pending = true;
__INSTR_DLV____INSTR_UPD__    }
}"""

# --------------------------------------------------------------------------- injection 3: envelope switch
ENVELOPE_FN = """bool isNextPeriodMsgEnv(){
    // E8: if ENFORCE_ENVELOPE=false, remove only the "all receivers' windows closed" condition.
    // (the previous-transfer-completed condition is kept -- releasing sender-side queuing would change what is verified)
    if(ENFORCE_ENVELOPE)    return isNextPeriodMsg();
    else{
        if(!ftxDrv[thisNode][iFtxDrv[thisNode]].pending[CH0] and
           !ftxDrv[thisNode][iFtxDrv[thisNode]].pending[CH1])    return true;
        else    return false;
    }
}
"""


INSTR_SUP = """        // E8 instrumentation: suppressing a 'new instance' by ground truth is a false suppression.
        // the comparison target is derived from mrxApp, so no extra state (only a 1-bit flag is added).
        if(hasDeliveredIn(thisNode) and (rxData != lastDeliveredData(thisNode))){
            sawFalseSuppress = true;
        }
"""
INSTR_DLV = ""
INSTR_UPD = ""


def build(base_xml, msgs, tid_domain, use_tid, enforce_env, instrument=True):
    s = base_xml

    # a raw '<' in an XML text node breaks the parser, so the injected strings are checked first.
    for name, frag in (('GLOBAL_DECL', GLOBAL_DECL), ('RX_ROUTINE_NEW', RX_ROUTINE_NEW),
                       ('ENVELOPE_FN', ENVELOPE_FN)):
        bad = re.findall(r'<(?!/?[a-zA-Z])', frag)
        if bad:
            raise SystemExit('%s contains %d unescaped < characters' % (name, len(bad)))

    # 1) MAX_MSG_NUM
    s, n = re.subn(r'const int MAX_MSG_NUM = \d+;',
                   'const int MAX_MSG_NUM = %d;' % msgs, s, count=1)
    assert n == 1, 'MAX_MSG_NUM not found'

    # 2) inject global declarations - appended after the rxCnt declaration
    anchor = 'int rxCnt[MAX_NODE][NUM_CH];'
    assert anchor in s, 'rxCnt anchor not found'
    decl = (GLOBAL_DECL
            .replace('__INSTR_DECL__', INSTR_DECL if instrument else '')
            .replace('__TID_DOMAIN__', str(tid_domain))
            .replace('__USE_TID__', 'true' if use_tid else 'false')
            .replace('__ENFORCE_ENV__', 'true' if enforce_env else 'false'))
    s = s.replace(anchor, anchor + '\n' + decl, 1)

    # 3) replace rxRoutine (instrumentation blocks included or omitted per instrument)
    m = re.search(r'void rxRoutine\(\)\{.*?\n\}', s, re.S)
    assert m, 'rxRoutine not found'
    rx = RX_ROUTINE_NEW
    rx = (rx.replace('__INSTR_SUP__', INSTR_SUP if instrument else '')
            .replace('__INSTR_DLV__', INSTR_DLV if instrument else '')
            .replace('__INSTR_UPD__', INSTR_UPD if instrument else ''))
    s = s[:m.start()] + rx + s[m.end():]

    # 4) add envelope wrapper function + replace the appP guard
    m = re.search(r'(bool isChStateBothNormal\(\)\{)', s)
    assert m, 'isChStateBothNormal not found'
    s = s[:m.start()] + ENVELOPE_FN + '\n' + s[m.start():]

    old_guard = '!someInterruptPending() and\nisNextPeriodMsg()'
    assert old_guard in s, 'appP guard not found'
    s = s.replace(old_guard, '!someInterruptPending() and\nisNextPeriodMsgEnv()', 1)

    return s


VARIANTS = [
    # (tag, msgs, tid_domain, use_tid, enforce_env, expected, description)
    ("MA_time_env",  2, 2, False, True,  "3 properties hold",
     "time only + envelope enforced - reproduces the earlier result (regression)"),
    ("MB_tid_env",   2, 2, True,  True,  "3 properties hold",
     "TID augmented + envelope enforced - does the augmentation preserve the properties"),
    ("MC_time_open", 2, 2, False, False, "Validity counterexample",
     "time only + envelope released - message loss by false suppression expected"),
    ("MD_tid_open",  2, 2, True,  False, "3 properties hold",
     "TID augmented + envelope released - does TID block false suppression"),
    ("ME_tid_wrap",  3, 2, True,  True,  "3 properties hold",
     "TID augmented + 3 instances + domain 2 => TID wrap-around reachable (Theorem 1)"),
    ("MF_time_wrap", 3, 2, False, True,  "3 properties hold",
     "time-only contrast with the same configuration - confirms wrap-around is harmless for time only too"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="")
    a = ap.parse_args()

    base = io.open(a.base, encoding="utf-8").read()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    only = set(x.strip() for x in a.only.split(",")) if a.only else None

    print("base : %s (%d bytes)" % (a.base, len(base)))
    # each variant is emitted twice: instrumented (_i) and non-instrumented.
    #   non-instrumented : for P1-P3 (the original three properties). Small state vector, cost similar to the original model.
    #   instrumented     : for P4/W1 (false-suppression ground truth). More expensive due to lastData + flag.
    for tag, msgs, td, tid, env, expect, desc in VARIANTS:
        if only and tag not in only:
            continue
        for instr, suffix in ((False, ""), (True, "_i")):
            xml = build(base, msgs, td, tid, env, instrument=instr)
            fn = out / ("FTD-DroneCAN_E8_%s%s.xml" % (tag, suffix))
            io.open(fn, "w", encoding="utf-8").write(xml)
        print("  generated %-16s (+_i) msgs=%d TID_DOMAIN=%d guard=%-4s envelope=%-5s | %s"
              % (tag, msgs, td, "TID" if tid else "time",
                 "enforced" if env else "released", expect))
        print("        %s" % desc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
