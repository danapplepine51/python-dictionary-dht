struct AllFingerTable {
  1: i32 idx_start;
  2: i32 idx_end;
  3: NodeID node;
}

typedef list<AllFingerTable> FingerTableList

struct NodeID {
  1: string id;
  2: string ip;
  3: i32 port;
}

service NodeService {
   string get(1:string key),
   void put(1:string key, 2:string value),

   NodeID findSuccessor(1:string key),
   NodeID findPredecessor(1:string key),
   NodeID findClosestPrecedingFinger(1:string key),

   NodeID getSuccessor(),
   NodeID getPredecessor(),
   
   void updatePredecessor(1:NodeID predecessor),
   void updateFingerTable(1:NodeID predecessor, 2:i32 i),
   void updateDHT(),
   FingerTableList showFingerTable()
}
