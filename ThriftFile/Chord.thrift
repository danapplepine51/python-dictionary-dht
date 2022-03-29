exception SystemException {
  1: optional string message
}

struct NodeID {
  1: string id;
  2: string ip;
  3: i32 port;
}

struct NodeToJoin {
  1: string assigned_id;
  2: NodeID given_node;
}

service Chord {
  // void setFingertable(1: list<NodeID> node_list),
  
  // NodeID findSuccesor(1: string key) 
  //   throws (1: SystemException systemException),

  // NodeID findPredecessor(1: string key) 
  //   throws (1: SystemException systemException),

  NodeID getRandomNode()
    throws (1: SystemException systemException),

  NodeToJoin getNodeForJoin(1: NodeID node),

  void postJoin(1: NodeID joined_node)

  // NodeID getNodeForClient(),

  // void PostJoin(),
}