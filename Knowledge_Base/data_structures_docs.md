# Data Structures Domain Knowledge Base

## 1. Arrays, Dynamic Arrays, Sparse Matrices, and Linked Lists

### Array vs Linked List
An array is a linear data structure that stores elements of the same data type in contiguous memory locations. Because memory is contiguous, arrays support random access by index in O(1) time, meaning constant time complexity. However, inserting or deleting an element in the middle of an array requires shifting subsequent elements, taking O(n) time, meaning linear time complexity proportional to the number of elements n. A linked list stores elements in non-contiguous nodes scattered in heap memory, where each node contains data and a pointer or reference to the next node. Linked lists have a dynamic size that grows and shrinks at runtime, and they allow O(1) or constant time insertion and deletion once the target node position is known, though finding an element requires sequential traversal in O(n) or linear time, and each node incurs extra memory overhead for storing pointers.

### Dynamic Arrays and Amortized Time Complexity
Dynamic arrays (such as std::vector in C++ or ArrayList in Java) wrap a fixed-size contiguous array and automatically resize when capacity is reached. When the underlying array becomes full, a new array of double the capacity (2n) is allocated, existing n elements are copied over in O(n) or linear time, and the old array is freed. Because this expensive O(n) resizing operation happens only after n insertions, aggregate analysis shows that the total cost of n insertions is approximately 2n operations, making the average or amortized time complexity per insertion O(1), meaning constant amortized time.

### Sparse Matrix Representation
A sparse matrix is a two-dimensional matrix in which the vast majority of elements are zero, and only a small fraction of elements are non-zero. Storing all elements in a standard 2D array wastes memory, so a sparse matrix stores only the non-zero values. In the Coordinate List (COO) or triplet format, each non-zero element is stored as a tuple of (row index, column index, value). In the Compressed Sparse Row (CSR) format, three one-dimensional arrays are used: an array of non-zero values, an array of column indices corresponding to those values, and a row pointer array that stores the starting index of each row in the values array, allowing fast row slicing and matrix-vector multiplication.

### Doubly Linked List
A doubly linked list is a linked data structure in which each node contains three fields: the data payload, a next pointer pointing to the successor node, and a prev (previous) pointer pointing to the predecessor node. This allows bidirectional traversal both forward and backward through the list. Furthermore, deleting a given node in a doubly linked list can be done in O(1) or constant time without needing to traverse from the head to find the previous node, at the cost of extra memory overhead for storing two pointers per node.

### Cycle Detection in a Singly Linked List (Floyd's Cycle-Finding Algorithm)
A cycle or loop in a singly linked list occurs when a node's next pointer points back to an earlier node in the list instead of pointing to NULL. Cycle detection is performed using Floyd's Cycle-Finding Algorithm, also known as the Tortoise and Hare algorithm, using two pointers: a slow pointer that moves one step at a time (slow = slow->next) and a fast pointer that moves two steps at a time (fast = fast->next->next). If there is no cycle, the fast pointer will reach NULL. If a cycle exists, the fast pointer will eventually lap and meet the slow pointer at the same node inside the cycle. This algorithm runs in O(n) or linear time complexity and uses O(1) or constant auxiliary space.

---

## 2. Stacks, Queues, Deques, and Monotonic Structures

### Stack and LIFO Principle
A stack is a linear abstract data type that operates on the Last-In, First-Out (LIFO) principle, meaning the last element inserted is the first one to be removed. Both insertion, called the push operation, and removal, called the pop operation, occur at the exact same end of the structure, referred to as the top pointer. Push, pop, and peek (viewing the top element) all execute in O(1) or constant time.

### Infix, Prefix, and Postfix Expressions with Stacks
Infix notation places the operator between operands, such as A + B, which requires parentheses and operator precedence rules to evaluate unambiguously. Prefix (Polish) notation places the operator before operands (+ A B), and Postfix (Reverse Polish) notation places the operator after operands (A B +). Postfix and prefix expressions do not require parentheses. A stack is used in the Shunting-Yard algorithm to convert infix expressions into postfix notation based on operator precedence and associativity, and a stack is also used to evaluate postfix expressions in a single left-to-right pass in O(n) or linear time by pushing operands onto the stack and popping two operands whenever an operator is encountered.

### Monotonic Stack
A monotonic stack is a stack whose elements are strictly maintained in either monotonically increasing or monotonically decreasing order from bottom to top. Before pushing a new element x onto the stack, any elements at the top of the stack that violate the monotonic order are popped off. Because each of the n elements is pushed onto the stack once and popped at most once, processing an entire array with a monotonic stack takes O(n) or linear amortized time. It is commonly used to solve the Next Greater Element problem, Next Smaller Element problem, Stock Span problem, and the Largest Rectangle in a Histogram problem.

### Queue and FIFO Principle
A queue is a linear data structure that operates on the First-In, First-Out (FIFO) principle, meaning the element that is inserted first is also removed first, just like a real-world waiting line. Elements are added at the back or rear end via the enqueue operation and removed from the front end via the dequeue operation in O(1) or constant time.

### Circular Queue (Ring Buffer)
In a standard array-based queue, as elements are enqueued and dequeued, the front and rear indices move forward, leaving empty, unutilized memory slots at the beginning of the array and causing a false overflow even when space is available. A circular queue (or ring buffer) solves this memory wastage by logically connecting the last index of the array back to the first index (index 0) to form a circle. Pointers wrap around using modulo arithmetic: rear = (rear + 1) % capacity, meaning the new rear index equals rear plus one modulo the capacity of the array.

### Deque (Double-Ended Queue)
A deque, or double-ended queue, is a generalized linear data structure that supports insertion and deletion of elements at both the front end and the rear end in O(1) or constant time. It can function as both a stack and a queue, and a monotonic deque is widely used to solve the Sliding Window Maximum problem in O(n) or linear time.

### LRU (Least Recently Used) Cache Implementation
An LRU Cache is a fixed-capacity cache that evicts the least recently accessed item when the cache is full. To achieve O(1) or constant time complexity for both get(key) and put(key, value) operations, an LRU Cache combines two data structures: a Hash Map and a Doubly Linked List. The Hash Map stores keys mapped directly to node pointers in the doubly linked list for O(1) lookup, while the Doubly Linked List maintains the order of elements from most recently used at the head to least recently used at the tail, allowing O(1) node removal, insertion at the head on access, and eviction from the tail when capacity is exceeded.

---

## 3. Hash Tables, Collision Resolution, and Probabilistic Structures

### Hash Table and Load Factor
A hash table stores key-value pairs and uses a deterministic hash function to transform a key into an integer hash code, which is then mapped via modulo arithmetic to an index in an underlying array of buckets or slots. On average, lookup, insertion, and deletion take O(1) or constant time, while in the worst case (when all keys collide into the same bucket) operations degrade to O(n) or linear time. The Load Factor (alpha) is defined as n / m, meaning the number of stored elements n divided by the total number of buckets m. When the load factor exceeds a predefined threshold (typically 0.75), the hash table performs rehashing by allocating a larger array (usually double the size) and reinserting all keys to keep collision probability low and maintain O(1) average performance.

### Hash Collisions, Separate Chaining, and Open Addressing
A hash collision occurs when a hash function maps two distinct keys to the exact same bucket index (h(k1) = h(k2)). Collisions are resolved using two primary techniques:
1. Separate Chaining: Each bucket in the array stores a pointer to a linked list (or balanced binary search tree when chains grow long, as in Java 8 HashMap) containing all key-value pairs that hashed to that index.
2. Open Addressing: All elements are stored directly inside the bucket array itself. When a collision occurs at index h(k), the table systematically probes alternative slots until an empty slot is found:
   - Linear Probing checks sequential slots: (h(k) + i) % m for i = 0, 1, 2... In other words, it adds step i to the hash index modulo table size m. Linear probing has great CPU cache locality but suffers from primary clustering, where consecutive occupied slots merge into long contiguous blocks.
   - Quadratic Probing checks slots at quadratic intervals: (h(k) + c1*i + c2*i^2) % m, meaning it adds a quadratic function of step i to the hash index. This eliminates primary clustering but can still cause secondary clustering (keys that hash to the same initial index follow the exact same probe sequence).
   - Double Hashing uses a second independent hash function h2(k) as the step size: (h1(k) + i * h2(k)) % m, meaning the probe offset is i multiplied by the second hash function modulo m. This eliminates both primary and secondary clustering.

### Bloom Filter
A Bloom Filter is a space-efficient probabilistic data structure created by Burton Howard Bloom that tests whether an element is a member of a set. It consists of a bit array of m bits (initially all set to 0) and k independent hash functions. When inserting an element, the bits at the k indices generated by the k hash functions are set to 1. To query whether an element is in the set, the k hash positions are checked: if any of the bits is 0, the element is definitely not in the set (meaning false negatives are impossible); if all k bits are 1, the element is probably in the set, though a false positive is possible because other inserted elements may have set those same bits. Elements cannot be deleted from a standard Bloom filter without using a Counting Bloom Filter.

### Skip List
A Skip List is a probabilistic, multi-layered linked list data structure that stores a sorted sequence of elements and provides O(log n) or logarithmic average time complexity for search, insertion, and deletion, serving as a simpler alternative to balanced binary search trees (like Red-Black trees). The bottom layer (Level 0) is an ordinary sorted linked list containing all elements, and each higher layer acts as an express lane that skips over multiple nodes below it, where a node in layer i is promoted to layer i + 1 with a fixed probability p (typically 1/2 or 1/4).

---

## 4. Binary Trees, Binary Search Trees, and Self-Balancing Trees

### Full vs Complete Binary Tree
A binary tree is a hierarchical tree structure in which each node has at most two children, referred to as the left child and the right child.
- Full Binary Tree (Strict/Proper Binary Tree): Every node in the tree has either exactly 0 children (a leaf node) or exactly 2 children; no node has only 1 child.
- Complete Binary Tree: Every level of the tree is completely filled with nodes, except possibly the last (bottom) level, and in the last level all nodes are packed as far to the left as possible. Because there are no gaps, a complete binary tree can be efficiently represented in a contiguous 1D array without pointers, where for a node at 0-based index i, its left child is at index 2i + 1 (two times i plus one), its right child is at index 2i + 2 (two times i plus two), and its parent is at floor((i - 1) / 2).

### Binary Tree Depth-First Traversals (Inorder, Preorder, Postorder)
Depth-first traversal visits nodes of a binary tree recursively in three standard orders:
1. Inorder Traversal (Left -> Root -> Right): Recursively traverse the left subtree, visit the root node, and recursively traverse the right subtree. In a Binary Search Tree (BST), inorder traversal visits all keys in non-decreasing sorted order.
2. Preorder Traversal (Root -> Left -> Right): Visit the root node first, then recursively traverse the left subtree, followed by the right subtree. Preorder is used for cloning trees and serializing prefix expressions.
3. Postorder Traversal (Left -> Right -> Root): Recursively traverse the left subtree, then the right subtree, and visit the root node last. Postorder is used for deleting/freeing tree nodes from bottom to top and computing subtree sizes.

### Binary Search Tree (BST)
A Binary Search Tree is a binary tree that satisfies the binary search property: for every node N, all keys stored in the left subtree of N are strictly less than N's key, and all keys stored in the right subtree of N are strictly greater than N's key. In a balanced BST, search, insertion, and deletion take O(log n) or logarithmic time complexity. However, if elements are inserted in sorted or reverse-sorted order, a standard BST degenerates into a skewed linked list of height n, degrading search, insertion, and deletion to O(n) or linear worst-case time.

### Threaded Binary Tree
In a standard binary tree with n nodes, there are 2n total child pointers, out of which n + 1 pointers (n plus one pointers) are wasted as NULL pointers. A Threaded Binary Tree replaces these wasted NULL left and right pointers in leaf and internal nodes with special pointers called threads: a NULL left pointer is made to point to the node's inorder predecessor, and a NULL right pointer is made to point to the node's inorder successor (using boolean tag bits to distinguish threads from real child pointers). This allows fast inorder traversal in O(1) auxiliary space without using recursion or an explicit stack.

### AVL Tree and Tree Rotations
An AVL Tree (named after Adelson-Velsky and Landis) is a strictly self-balancing Binary Search Tree in which the Balance Factor of every node—defined as height(left subtree) - height(right subtree), meaning the height of the left subtree minus the height of the right subtree—must always be -1, 0, or +1. Because the height is strictly bounded by O(log n), search, insertion, and deletion are guaranteed to run in O(log n) worst-case time. Whenever an insertion or deletion causes any node's balance factor to become -2 or +2, the tree restores balance locally using one of four rotations:
1. Left-Left (LL) Imbalance: Fixed with a single Right Rotation.
2. Right-Right (RR) Imbalance: Fixed with a single Left Rotation.
3. Left-Right (LR) Imbalance: Fixed with a double rotation consisting of a Left Rotation on the left child followed by a Right Rotation on the unbalanced node.
4. Right-Left (RL) Imbalance: Fixed with a double rotation consisting of a Right Rotation on the right child followed by a Left Rotation on the unbalanced node.

### Red-Black Tree vs AVL Tree
A Red-Black Tree is a self-balancing Binary Search Tree where every node stores an extra color bit (Red or Black) and satisfies four invariants: the root is always Black, all NULL leaves are Black, a Red node cannot have a Red parent or Red child (no two consecutive Red nodes), and every path from any node down to its descendant NULL leaves contains the exact same number of Black nodes (called the Black Height). This guarantees that the longest root-to-leaf path is no more than twice the length of the shortest path, bounding height to at most 2 log2(n + 1).
Comparison: AVL trees are more strictly balanced than Red-Black trees, so AVL trees have a smaller height and provide faster lookup/search performance for read-heavy workloads. Red-Black trees are more loosely balanced, requiring at most O(1) rotations (maximum 2 rotations for insertion and 3 for deletion) plus recoloring, making Red-Black trees faster for insertion-heavy and deletion-heavy workloads (which is why C++ std::map, Java TreeMap, and the Linux CFS scheduler use Red-Black trees).

### Splay Tree and Treap
- Splay Tree: A self-adjusting Binary Search Tree that does not store any balance factor or color bits. Whenever a node is accessed (searched, inserted, or deleted), the tree performs a splaying operation (a sequence of Zig, Zig-Zig, and Zig-Zag rotations) to move that recently accessed node all the way to the root of the tree. Splay trees provide O(log n) amortized time complexity per operation and exploit temporal locality of reference by keeping frequently accessed elements near the root.
- Treap (Tree + Heap): A randomized binary search tree in which each node holds both a search key and a randomly generated numeric priority. The nodes are arranged so that the keys satisfy the Binary Search Tree property (left < root < right) while the random priorities simultaneously satisfy the Heap property (parent priority > child priority). Because priorities are assigned randomly, the expected height of a Treap is O(log n) with high probability, guaranteeing O(log n) expected time for search, insert, and delete.

---

## 5. Heaps, Priority Queues, and Advanced Tree Structures

### Binary Heap and O(n) Heap Construction
A Binary Heap is a Complete Binary Tree (stored compactly in an array) that satisfies the Heap Ordering Property:
- Max-Heap: For every node, the key of the parent is greater than or equal to the keys of its children, so the maximum element is always at the root (index 0).
- Min-Heap: For every node, the key of the parent is less than or equal to the keys of its children, so the minimum element is always at the root (index 0).
Inserting an element (sift-up/bubble-up) and extracting the root element (sift-down/heapify-down) both take O(log n) time, while peeking at the root takes O(1) time.
Building a Binary Heap from an unsorted array of n elements using Floyd's bottom-up heapify algorithm (calling sift-down starting from the last non-leaf node at index floor(n/2) - 1 down to index 0) takes O(n) or linear time complexity—not O(n log n)—because most nodes sit near the bottom of the tree and travel only a constant number of levels, forming a convergent mathematical series sum(h / 2^h) = O(n).

### Priority Queue
A Priority Queue is an abstract data type similar to a regular queue, except each element is associated with a priority value, and the element with the highest priority (or lowest value in a min-priority queue) is always dequeued first regardless of insertion order. It is most commonly implemented using a Binary Heap, supporting insert in O(log n) time, extract-min/max in O(log n) time, and peek in O(1) time.

### Trie (Prefix Tree) and Suffix Tree / Suffix Array
- Trie (Prefix Tree): An m-ary search tree used for storing a dynamic set of strings over an alphabet, where the root represents an empty string, each edge/node represents a single character, and nodes mark whether a complete word ends at that node. Searching, inserting, or checking a prefix of a string of length L takes O(L) time, meaning time proportional only to the string length L and independent of how many words are stored in the Trie. Tries are widely used for autocomplete, spell checking, and IP routing tables (longest prefix matching).
- Suffix Tree and Suffix Array: A Suffix Tree is a compressed Trie containing all suffixes of a given string of length n, built in O(n) time using Ukkonen's algorithm. A Suffix Array is a space-efficient sorted array of the starting indices of all suffixes of a string, often paired with an LCP (Longest Common Prefix) array. Both structures enable ultra-fast substring pattern matching, finding the longest repeated substring, and finding the longest common substring in linear time.

### Segment Tree and Fenwick Tree (Binary Indexed Tree)
- Segment Tree: A balanced binary tree built over an array of n elements where each node stores aggregate information (such as range sum, range minimum, or range maximum) for a specific interval [L, R]. Leaf nodes represent individual array elements, and internal nodes merge the results of their left and right children. A Segment Tree uses O(n) space (specifically an array of size 4n), can be built in O(n) time, and supports both range queries and point updates (or range updates using Lazy Propagation) in O(log n) or logarithmic time.
- Fenwick Tree (Binary Indexed Tree / BIT): A compact 1D array-based data structure of size n + 1 that computes prefix sums and performs point updates in O(log n) time while using exactly O(n) space—less memory and simpler code than a Segment Tree. It navigates parent and child intervals by isolating and adding or subtracting the Least Significant Bit (LSB) of an index i using the bitwise two's complement expression i & (-i), meaning i bitwise-AND negative i.

### B-Tree and K-D Tree
- B-Tree: A self-balancing m-ary search tree designed for block-based disk and SSD storage systems. Unlike a binary tree that has only 2 children per node, a B-Tree node can store hundreds of keys and child pointers (high fanout), packed to match the size of a disk block/page (e.g., 4 KB or 16 KB). This keeps the height of the tree very shallow (typically 3 to 4 levels for millions of records) and minimizes slow disk I/O operations.
- K-D Tree (K-Dimensional Tree): A space-partitioning binary search tree used to organize points in a k-dimensional space. At each level of the tree, nodes split the space along one coordinate axis, cycling through the k dimensions as depth d increases (splitting on axis d % k, meaning depth d modulo k). K-D Trees are used for multidimensional range queries and nearest-neighbor searches.

---

## 6. Graphs, Graph Traversals, Shortest Paths, and Spanning Trees

### Graph Representations: Adjacency Matrix vs Adjacency List
A Graph G = (V, E) consists of a set of vertices (nodes) V and a set of edges E connecting pairs of vertices.
1. Adjacency Matrix: A 2D array of size V x V (V by V) where entry matrix[u][v] is 1 (or the edge weight w) if an edge exists from vertex u to vertex v, and 0 (or infinity) otherwise. It uses O(V^2) or V-squared space regardless of the number of edges, supports checking if an edge (u, v) exists in O(1) constant time, and requires O(V) time to iterate over all neighbors of a vertex. It is best suited for dense graphs where the number of edges E is close to V^2.
2. Adjacency List: An array of V lists, where list[u] contains all vertices v adjacent to u. It uses O(V + E) space, meaning space proportional to the number of vertices V plus the number of edges E, and allows iterating over a vertex's neighbors in time proportional to its degree. It is strongly preferred for sparse graphs where E is much smaller than V^2.

### Breadth-First Search (BFS) vs Depth-First Search (DFS)
Both BFS and DFS traverse a graph in O(V + E) time (when using an adjacency list):
- Breadth-First Search (BFS): Explores the graph level by level outward from the source vertex using a FIFO Queue. Because it visits all vertices at distance d before any vertex at distance d + 1, BFS is guaranteed to find the shortest path (minimum number of edges) from the source in an unweighted graph.
- Depth-First Search (DFS): Explores as deep as possible along each branch before backtracking, implemented using recursion or an explicit LIFO Stack. DFS is the backbone for cycle detection, topological sorting, finding connected components, and finding bridges and articulation points.

### Bipartite Graph Check
A Bipartite Graph is a graph whose vertices can be partitioned into two disjoint and independent sets U and V such that every edge in the graph connects a vertex in U to a vertex in V (no edge connects two vertices within the same set). A graph is bipartite if and only if it contains no cycles of odd length. You can check if a graph is bipartite in O(V + E) time using graph 2-coloring via BFS or DFS: assign the starting vertex color 0, assign all its neighbors color 1, and if you ever encounter an edge connecting two vertices that already have the same color, an odd cycle exists and the graph is not bipartite.

### Topological Sorting
Topological Sorting is a linear ordering of the vertices of a Directed Acyclic Graph (DAG) such that for every directed edge u -> v (from vertex u to vertex v), vertex u comes before vertex v in the ordering. Topological sort is impossible if the directed graph contains a cycle. It is used for task scheduling, build dependency resolution, and course prerequisite ordering, and is computed in O(V + E) time using either:
1. Kahn's Algorithm (BFS-based): Repeatedly enqueue vertices with in-degree 0, remove them from the graph, and decrement the in-degrees of their neighbors.
2. DFS-based Algorithm: Perform DFS and push each vertex onto a stack after all of its descendants have finished being visited (reverse postorder).

### Disjoint Set (Union-Find) Data Structure
A Disjoint Set (or Union-Find) data structure maintains a collection of non-overlapping (disjoint) dynamic subsets over a universe of elements. It supports two primary operations: Find(x), which returns the representative root of the set containing x, and Union(x, y), which merges the sets containing x and y. By combining two optimizations—Path Compression (making every node visited during Find(x) point directly to the root) and Union by Rank or Size (always attaching the shorter/smaller tree under the root of the taller/larger tree)—both operations run in O(alpha(n)) amortized time, where alpha(n) is the Inverse Ackermann function, which is less than 5 for all practical values of n, making it effectively O(1) or constant time. It is used to track connected components, detect cycles in undirected graphs, and implement Kruskal's MST algorithm.

### Minimum Spanning Tree (MST): Prim's vs Kruskal's Algorithm
Given a connected, undirected, edge-weighted graph with V vertices, a Spanning Tree is a subgraph that connects all V vertices together using exactly V - 1 edges (V minus one edges) without forming any cycles. A Minimum Spanning Tree (MST) is a spanning tree whose sum of edge weights is as small as possible.
- Kruskal's Algorithm (Edge-based Greedy): Sorts all E edges in non-decreasing order of weight in O(E log E) time and iterates through the sorted edges, adding each edge to the MST if it does not form a cycle with previously chosen edges (checked in near-constant time using Disjoint Set Union-Find). Kruskal's runs in O(E log E) or O(E log V) time and is preferred for sparse graphs.
- Prim's Algorithm (Vertex-based Greedy): Starts from an arbitrary source vertex and grows a single tree by repeatedly extracting the minimum-weight edge that connects a vertex inside the MST to a vertex outside the MST using a Min-Priority Queue (Min-Heap). Prim's runs in O(E log V) time with a binary heap (or O(E + V log V) with a Fibonacci heap) and is preferred for dense graphs.

### Shortest Path Algorithms: Dijkstra, Bellman-Ford, and Floyd-Warshall
1. Dijkstra's Algorithm (Single-Source Shortest Path for Non-Negative Weights): Uses a greedy approach with a Min-Priority Queue to repeatedly select the unvisited vertex u with the smallest known distance from the source and relax all its outgoing edges (u, v) by checking if dist[u] + weight(u, v) < dist[v]. It runs in O((V + E) log V) time with a binary heap. Limitation: Dijkstra's algorithm fails on graphs with negative edge weights because once a vertex is extracted from the priority queue, its shortest distance is assumed to be finalized, which can be violated later by a negative-weight edge.
2. Bellman-Ford Algorithm (Single-Source Shortest Path with Negative Weights): Relaxes all E edges in the graph sequentially for V - 1 iterations (V minus one iterations), running in O(V * E) time, meaning time proportional to V multiplied by E. Unlike Dijkstra's, Bellman-Ford correctly handles negative edge weights. Furthermore, by running one additional V-th pass over all edges, if any distance can still be reduced, Bellman-Ford detects the presence of a Negative Weight Cycle.
3. Floyd-Warshall Algorithm (All-Pairs Shortest Path): A dynamic programming algorithm that computes the shortest paths between every pair of vertices (i, j) in a weighted graph using three nested loops over an intermediate vertex k: dist[i][j] = min(dist[i][j], dist[i][k] + dist[k][j]). It runs in O(V^3) or V-cubed time complexity and O(V^2) space, works with negative edge weights, and detects negative cycles if any diagonal entry dist[i][i] becomes negative.

### Strongly Connected Components (SCC) and Articulation Points
- Strongly Connected Components (SCC): In a directed graph, a Strongly Connected Component is a maximal subset of vertices C such that every vertex in C is reachable from every other vertex in C (u can reach v and v can reach u). All SCCs of a directed graph can be found in O(V + E) linear time using either Kosaraju's Algorithm (which runs two DFS passes: one on the original graph to record finish times, and one on the transposed/reversed graph) or Tarjan's SCC Algorithm (which uses a single DFS pass with discovery times, low-link values, and a stack).
- Articulation Point (Cut Vertex) and Bridge: In an undirected graph, an Articulation Point is any vertex whose removal (along with all edges incident to it) increases the number of connected components in the graph, representing a single point of failure in a network. Similarly, a Bridge (Cut Edge) is an edge whose removal increases the number of connected components. Both are found in O(V + E) time using Tarjan's DFS algorithm by tracking discovery time disc[u] and lowest reachable ancestor time low[u].