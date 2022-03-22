service DictionaryOps {
   string get(1:string key),
   void put(1:string key, 2:string value)
   void updateDHT()
}
