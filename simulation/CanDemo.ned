//
// 2-node CAN demo network
//
simple CanBus
{
    parameters:
        double bitrate = default(1e6);            // nominal (arbitration) bit rate [bps]
        double dataBitrate = default(5e6);        // FD data-phase bit rate [bps]
        string mode = default("classic");         // "classic" | "fd"
        string errorModel = default("none");      // "none" | "iid" | "ge"
        double ber = default(0);                  // BER of the iid model
        double geTauG @unit(s) = default(1s);     // GE: mean Good-state dwell
        double geTauB @unit(s) = default(50ms);   // GE: mean Bad-state dwell
        double geBerG = default(0);               // GE: Good-state BER
        double geBerB = default(0);               // GE: Bad-state BER
        bool retransmit = default(true);          // CAN automatic retransmission
        int errorFrameBits = default(20);         // error frame + recovery overhead [bits @nominal]
        int lastBitEvery = default(0);            // N>0: inject a last-bit error every Nth transmission
        bool lastBitNoRetx = default(false);      // true: retransmission impossible on injection (emulates sender halt -> IMO)
        int lastBitMissGate = default(-1);        // receiving gate that fails to accept (-1 = last gate)
        double downStart @unit(s) = default(0s);  // complete channel loss interval (downEnd<=downStart = none)
        double downEnd @unit(s) = default(0s);
        // Common-cause failure (2026-09-22): GE process shared by both buses
        double cmBeta = default(0);               // beta-factor: fraction of bad-state error intensity due to the common cause (0 = original independent model)
        double cmTauG @unit(s) = default(1s);     // common GE: mean Good dwell
        double cmTauB @unit(s) = default(50ms);   // common GE: mean Bad dwell
        bool cmDriver = default(false);           // the one bus with true drives the shared process (uses local RNG 1)
        @display("i=block/dispatch");
    gates:
        inout port[];
}

simple CanApp
{
    parameters:
        bool sender = default(false);
        double startTime @unit(s) = default(1ms);
        double period @unit(s) = default(2.5ms);   // F01 = 400 Hz
        int canId = default(0);
        int payloadB = default(8);                 // data bytes (classic 8B -> 160 bits, baseline message-set convention)
        int watchId = default(-1);                 // canId for latency statistics (-1 = all)
        @signal[e2eLatency](type=simtime_t);
        @statistic[e2eLatency](title="end-to-end latency"; record=vector,histogram,stats);
        @display("i=block/app");
    gates:
        inout port;
}

network CanDemoNetwork
{
    submodules:
        bus: CanBus;
        nodeA: CanApp;   // sender (FCC role, F01 class)
        nodeB: CanApp;   // receiver (ESC role)
        nodeC: CanApp;   // background load (optional)
    connections:
        nodeA.port <--> bus.port++;
        nodeB.port <--> bus.port++;
        nodeC.port <--> bus.port++;
}
