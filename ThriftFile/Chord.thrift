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

  NodeID getRandomNode()
    throws (1: SystemException systemException),

  NodeToJoin getNodeForJoin(1: NodeID node),

  void postJoin(1: NodeID joined_node)

  // NodeID getNodeForClient(),

  // void PostJoin(),
}