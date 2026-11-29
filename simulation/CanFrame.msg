//
// 2-node CAN demo - frame message definition (schema v0)
// Wire occupancy of a real CAN frame is expressed by frameBits (worst-case approximation including stuffing).
//
message CanFrame
{
    int canId;             // lower value = higher priority (CAN arbitration rule)
    int payloadB = 8;      // data bytes - wire time is computed by the bus per mode
                           //   classic: (80+10n) bits @ nominal   /   FD: 50 bits @ nominal + (8n+45) bits @ data rate (conservative approximation)
    long srcNode;
    long seq = 0;          // accounting sequence number (ground truth - not present in real FTD-CAN frames)
    int channel = 0;       // transmit channel (0=A, 1=B) - diagnostic
    int frameIdx = 0;      // order within a multi-frame transfer (DroneCAN transfer semantics)
    int framesTotal = 1;   // frames per transfer (1 = single frame)
    double deadlineS = 0;  // per-flow deadline [s] - convenience for distributing the static message-set configuration (not transmission overhead)
    double windowS = 0;    // per-flow dedup window [s] = value computed from Eq. (19)(20) - likewise for configuration distribution
    double horizonS = 0;   // per-flow TID suppression horizon [s] (rev2 guard variants tidH/tidFwd) - for configuration distribution
    double txDeadlineS = 0; // transmit deadline [s] (2026-09-27): 0 = none. If the age before transmission start exceeds it, the bus discards the frame (including mailbox abort)
}
