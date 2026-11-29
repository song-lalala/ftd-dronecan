// v3.66 remaining queries (2: Agreement, 3: At-most-once)
A[] forall(numRcvNode:int[1, NUM_NODES])( forall(nthMtxReq:int[0, MAX_MSG_REQ])( hasCorrectMrxFinished(numRcvNode, nthMtxReq) imply hasCorrectMrxAtOtherNode(numRcvNode, nthMtxReq) ) )
A[] forall(numRcvNode:int[1, NUM_NODES]) !hasDupMsg(numRcvNode)
