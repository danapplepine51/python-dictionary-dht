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

struct NodeToJoin {
  1: string assigned_id;
  2: NodeID neighbor_node;
}

service SuperNodeService {

  NodeID getRandomNode(),

  NodeToJoin getNodeForJoin(1: NodeID node),

  void postJoin(1: NodeID joined_node),

  FingerTableList showAllFingerTable()
}