# Database Management Systems (DBMS) Domain Knowledge Base

## 1. Database Architecture & Data Independence

### Three-Schema Architecture
The Three-Schema Architecture separates a database system into three distinct levels of abstraction to isolate user applications from physical database storage details:
1. Internal Level (Physical Schema): Describes the physical storage structure of the database on disk. It defines file organizations, byte-level data structures, indexing mechanisms like B+ Trees and hash indexes, block allocation, and data compression or encryption methods.
2. Conceptual Level (Logical Schema): Describes the logical structure of the whole database for a community of users. It hides physical storage complexities and focuses on entities, data types, relationships, user operations, and integrity constraints.
3. External Level (View Schema): Describes specific subsets of the database tailored to particular user groups or application programs, hiding the rest of the database from those users for security and simplicity.

### Data Independence
Data independence is the capacity to modify the schema at one level of a database system without having to alter the schema at the next higher level.
- Physical Data Independence: The ability to modify the internal physical schema—such as changing file organizations, switching from HDD to NVMe storage, adding or dropping indexes, or altering hashing algorithms—without having to change the conceptual schema or rewrite application programs.
- Logical Data Independence: The ability to modify the conceptual schema—such as adding new entities, attributes, or relationships, or splitting and merging tables—without having to change the external views or application code. Logical data independence is harder to achieve than physical data independence because application programs are heavily dependent on the logical structure of the data they access.

---

## 2. Entity-Relationship (ER) Modeling & Relational Keys

### ER Diagrams, Weak Entities, and Cardinality
An Entity-Relationship (ER) Diagram is a high-level conceptual data model that visually represents database structures in terms of Entities, which are real-world objects, Attributes, which are properties of entities, and Relationships, which are associations among entities.
- Weak Entity: An entity that cannot be uniquely identified by its own attributes alone and therefore lacks a primary key of its own. It depends on a Strong or Owner Entity for its existence through an Identifying Relationship, which is represented by a double diamond. A weak entity uses a Partial Key or Discriminator with a dashed underline, and its primary key is formed by combining the owner entity's primary key with its own partial key.
- Cardinality Ratio: Specifies the maximum number of relationship instances that an entity can participate in. The standard cardinality ratios for binary relationships are One-to-One (1:1), One-to-Many (1:N), and Many-to-Many (M:N).
- Generalization and Specialization: Generalization is a bottom-up design process that combines multiple lower-level entities sharing common features into a single higher-level superclass. Specialization is a top-down design process that divides a high-level entity into specialized sub-entities based on distinguishing characteristics. Both model an IS-A relationship and support attribute inheritance.
- Aggregation: An abstraction concept in Extended ER modeling where a relationship set and its participating entity sets are treated as a single higher-level abstract entity set so that it can participate in another relationship, modeling a relationship among relationships.

### Relational Keys & Referential Integrity
- Superkey: Any attribute or set of attributes that uniquely identifies a tuple or row within a relation. Adding extra attributes to a superkey still yields a valid superkey.
- Candidate Key: A minimal superkey—a superkey from which no attribute can be removed without losing the uniqueness property, meaning it contains no redundant attributes. Every relation has at least one candidate key.
- Primary Key vs. Unique Key: A Primary Key is the candidate key chosen by the database designer as the principal means of uniquely identifying tuples in a relation; it cannot contain NULL values due to the Entity Integrity Constraint, and there can be only one primary key per table. A Unique Key also enforces uniqueness across column values, but a table can have multiple unique keys, and a unique key allows NULL values, typically one NULL per column in standard SQL implementations.
- Foreign Key & Referential Integrity: A Foreign Key is a set of attributes in a child or referencing relation that references the Primary Key or Unique Key of a parent or referenced relation. Referential Integrity ensures that any non-NULL value appearing in a foreign key column must match an existing primary key value in the referenced parent table, preventing orphan records. In other words, foreign keys maintain referential integrity by ensuring no orphan records exist in child tables.
- Cascading Actions: When a parent row's primary key is updated or deleted, referential integrity is maintained using cascading rules: ON DELETE CASCADE automatically deletes matching child rows; ON UPDATE CASCADE automatically updates matching foreign key values in child rows; ON DELETE SET NULL sets child foreign keys to NULL; and RESTRICT or NO ACTION rejects the parent modification if child rows exist.

---

## 3. Relational Algebra & Relational Calculus

- Relational Algebra: A procedural query language that takes one or two relations as input and produces a new relation as output. It specifies how to retrieve the desired data step-by-step using fundamental operators: Selection sigma (filters rows horizontally), Projection pi (selects columns vertically and removes duplicates), Union cup, Set Difference minus, Cartesian Product cross join, Rename rho, and derived operators like Natural Join bowtie, Theta Join, and Division. In other words, relational algebra is a procedural query language utilizing selection and projection operators to manipulate relations.
- Relational Calculus: A non-procedural or declarative formal query language based on mathematical predicate logic. It specifies what data is to be retrieved without specifying the sequence of operations to retrieve it. It exists in two forms: Tuple Relational Calculus where variables range over tuples, and Domain Relational Calculus where variables range over attribute domains. Relational algebra and safe relational calculus are expressively equivalent according to Codd's Theorem.

---

## 4. Functional Dependencies & Database Normalization

### Functional Dependencies & Armstrong's Axioms
A Functional Dependency, denoted as X -> Y (X functionally determines Y), is a constraint between two sets of attributes in a relation such that if two tuples have the same value for determinant attributes X, they must also have the same value for dependent attributes Y. In other words, a functional dependency X -> Y means the value of attribute X uniquely determines the value of attribute Y.
Armstrong's Axioms are a sound and complete set of inference rules used to deduce the closure of all functional dependencies (F+) on a relational schema:
1. Reflexivity: If Y is a subset of X, then X -> Y (trivial dependency). In other words, reflexivity states that if attribute set Y is a subset of attribute set X, then X functionally determines Y, which is a trivial functional dependency.
2. Augmentation: If X -> Y, then XZ -> YZ for any attribute set Z. In other words, augmentation states that if X determines Y, adding attribute set Z to both sides preserves the functional dependency.
3. Transitivity: If X -> Y and Y -> Z, then X -> Z. In other words, transitivity states that if X determines Y and Y determines Z, then X transitively determines Z.

### Normalization & Normal Forms
Normalization is the systematic process of decomposing unsatisfactory relations by splitting their attributes into smaller, well-structured relations to reduce data redundancy and improve data integrity by eliminating insertion, update, and deletion anomalies.
- First Normal Form (1NF): A relation is in 1NF if the domain of every attribute contains only atomic and indivisible values, and there are no repeating groups, arrays, or multi-valued attributes in any tuple.
- Second Normal Form (2NF): A relation is in 2NF if it is in 1NF and every non-prime attribute (an attribute not part of any candidate key) is fully functionally dependent on the whole of every candidate key. In other words, 2NF eliminates partial dependencies, meaning no non-prime attribute depends on only a proper subset of a composite candidate key.
- Third Normal Form (3NF): A relation is in 3NF if it is in 2NF and no non-prime attribute is transitively dependent on any key, eliminating transitive dependencies where X -> Y and Y -> Z with Y not being a key. Formally, for every non-trivial functional dependency X -> A, either X is a superkey or A is a prime attribute.
- Boyce-Codd Normal Form (BCNF): A stricter version of 3NF. A relation is in BCNF if for every non-trivial functional dependency X -> Y, X must be a superkey. Unlike 3NF, BCNF does not make an exception when Y is a prime attribute, meaning every determinant must be a superkey.
- Fourth Normal Form (4NF): A relation is in 4NF if it is in BCNF and contains no non-trivial multi-valued dependencies X twoheadrightarrow Y where X is not a superkey. In other words, 4NF separates independent 1:N multi-valued facts stored in the same table.
- Fifth Normal Form (5NF / Project-Join Normal Form): A relation is in 5NF if it is in 4NF and every non-trivial join dependency is implied by the candidate keys of the relation, ensuring the relation cannot be further non-loss decomposed into smaller tables.

### Decomposition Properties & Denormalization
- Lossless Join Decomposition: A decomposition of relation R into R1 and R2 is lossless or non-additive if joining R1 and R2 via a natural join reconstructs the exact original relation R without generating any spurious or extraneous tuples. Mathematically, this holds if and only if the intersection of R1 and R2 functionally determines R1, or the intersection of R1 and R2 functionally determines R2, meaning the common attributes form a superkey for at least one of the decomposed relations.
- Dependency Preserving Decomposition: A decomposition is dependency preserving if the union of the projections of functional dependencies onto the individual decomposed relations has the exact same closure as the original dependency set. This allows all functional dependencies to be enforced by checking individual tables without executing expensive joins.
- Denormalization: The intentional introduction of redundancy into a normalized database schema, such as merging tables or pre-storing joined attributes, to reduce expensive runtime joins and accelerate read query performance, trading off slightly slower write operations and extra storage.

---

## 5. Indexing Structures & Query Optimization

### B-Trees, B+ Trees, and Index Types
- B-Tree vs. B+ Tree: Both are self-balancing multi-way search trees optimized for block-based disk storage with high fanout to minimize disk I/O. In a B-Tree, search keys and actual data record pointers are stored in both internal nodes and leaf nodes. In a B+ Tree, internal nodes store only routing search keys, allowing higher fanout and shallower tree height, while all actual data pointers and records reside exclusively in the leaf nodes, and all leaf nodes are connected sequentially via a doubly linked list to support fast range queries.
- Clustered vs. Non-Clustered Index: A Clustered Index dictates the actual physical sort order of the data rows on disk, meaning a table can have at most one clustered index, usually built on the Primary Key. A Non-Clustered or Secondary Index maintains a separate B+ Tree structure whose leaf nodes contain the indexed key plus a row pointer or clustered key pointing to the actual data row, allowing multiple non-clustered indexes per table.
- Dense Index vs. Sparse Index: A Dense Index contains an index entry consisting of search key plus pointer for every single search key value and every record in the data file. A Sparse Index contains index entries for only some search key values, typically one entry per disk data block, and requires the underlying data file to be physically sorted on the search key, using less space and having lower maintenance overhead than a dense index.

### Query Optimization
Query Optimization is the phase in query processing where the DBMS query optimizer evaluates multiple candidate execution plans for a given SQL query and selects the most efficient execution plan with the lowest estimated cost, measured in disk I/O, CPU cycles, and memory or network usage. It combines Heuristic or Rule-Based Optimization, which applies relational algebra equivalences like pushing selections sigma and projections pi down the query tree before joins, and Cost-Based Optimization, which uses catalog statistics like table cardinality, histograms, and index selectivity to choose optimal join orders and physical join algorithms.

---

## 6. Transaction Management, Concurrency Control & Recovery

### ACID Properties & Transaction Schedules
A Transaction is a single logical unit of work that accesses and updates database items. To maintain database integrity despite concurrent access and system failures, transactions must satisfy the ACID properties:
- Atomicity: Either all operations of the transaction are reflected properly in the database, or none are, which is enforced by the Recovery Manager via Undo logging ensuring all-or-nothing execution.
- Consistency: Execution of a transaction in isolation preserves the consistency of the database, transforming it from one valid state satisfying all integrity constraints to another valid state.
- Isolation: Even though multiple transactions execute concurrently, each transaction is unaware of other concurrent transactions, and intermediate uncommitted states are hidden, which is enforced by the Concurrency Control Manager.
- Durability: Once a transaction successfully commits, its modifications persist permanently in the database even if the system crashes immediately afterward, which is enforced via Redo logging and Write-Ahead Logging ensuring reliable processing of database transactions.

### Concurrency Anomalies & Isolation Levels
When concurrent transactions interleave without proper isolation, read and write anomalies occur:
- Dirty Read (Write-Read Conflict): Transaction T2 reads a data item modified by Transaction T1 before T1 commits. If T1 subsequently aborts or rolls back, T2 has read invalid dirty data that never logically existed.
- Non-Repeatable Read (Read-Write Conflict): Transaction T1 reads a data item twice, and between the two reads, Transaction T2 modifies and commits that item, causing T1 to receive two different values for the same row.
- Phantom Read: Transaction T1 executes a query returning a set of rows satisfying a WHERE condition; Transaction T2 then inserts or deletes committed rows that match that same condition, so when T1 re-runs the query, new phantom rows appear or disappear.
- Four SQL Isolation Levels: Ordered from lowest isolation and highest concurrency to highest isolation and lowest concurrency:
  1. Read Uncommitted: Allows dirty reads, non-repeatable reads, and phantom reads.
  2. Read Committed: Prevents dirty reads by reading only committed data, but allows non-repeatable reads and phantom reads.
  3. Repeatable Read: Prevents dirty reads and non-repeatable reads, but may allow phantom reads in standard SQL, though engines like PostgreSQL and InnoDB prevent phantoms here via MVCC and gap locks.
  4. Serializable: The strictest level; prevents dirty reads, non-repeatable reads, and phantom reads, guaranteeing that concurrent execution is equivalent to some serial execution order.

### Serializability & Recoverability of Schedules
- Conflict Serializability vs. View Serializability: A schedule is Conflict Serializable if it can be transformed into a serial schedule by swapping consecutive non-conflicting operations. It is tested in polynomial time by constructing a Precedence or Serialization Graph where nodes are transactions and directed edges represent read-write, write-read, or write-write conflicts; if the precedence graph is acyclic and has no cycles, the schedule is conflict serializable. View Serializability is a broader condition where a schedule is view-equivalent to a serial schedule, possessing the same initial reads, same intermediate read-from relationships, and same final writes. Every conflict-serializable schedule is view-serializable, but a view-serializable schedule that is not conflict-serializable must contain blind writes where a value is written without reading it first.
- Recoverable vs. Cascadeless Schedules: A schedule is Recoverable if whenever Transaction Tj reads a data item previously written by Ti, the commit operation of Ti appears before the commit operation of Tj, respecting commit order dependency. A Cascadeless Schedule is a stricter subset where Tj is only allowed to read a data item after the transaction Ti that wrote it has already committed, which completely prevents cascading rollbacks where aborting one transaction forces a chain of other transactions to roll back.

### Concurrency Control Protocols & Deadlocks
- Two-Phase Locking (2PL): Ensures conflict serializability by requiring every transaction to acquire and release locks in two distinct phases:
  1. Growing Phase: A transaction may acquire locks, such as Shared S locks for reading and Exclusive X locks for writing, and upgrade locks, but may not release any lock.
  2. Shrinking Phase: A transaction may release locks or downgrade locks, but may not acquire any new locks.
- Strict 2PL vs. Rigorous 2PL: Basic 2PL ensures conflict serializability but is susceptible to cascading rollbacks and deadlocks. Strict 2PL requires a transaction to hold all its Exclusive write locks until it commits or aborts, guaranteeing strict and cascadeless schedules. Rigorous 2PL requires a transaction to hold both Shared read locks and Exclusive write locks until it commits or aborts, making the serialization order identical to the commit order.
- Deadlocks in DBMS: A deadlock occurs when two or more transactions are blocked in a circular wait, each waiting for a lock currently held by another transaction in the cycle.
  - Deadlock Prevention: Uses timestamp-based preemption schemes: Wait-Die, which is non-preemptive where an older transaction waits for a younger one, and a younger transaction dies or rolls back if requesting a lock held by an older transaction; and Wound-Wait, which is preemptive where an older transaction wounds or preempts a younger transaction, and a younger transaction waits for an older one.
  - Deadlock Detection & Recovery: Builds a directed Wait-For Graph where an edge Ti -> Tj means Ti is waiting for Tj to release a lock, and periodically checks for cycles; when a cycle is found, a victim transaction is selected and rolled back completely or partially to break the deadlock and allow transactions blocked by locks to proceed.
- Timestamp Ordering Protocol & Thomas' Write Rule: A deadlock-free, lock-free concurrency protocol that assigns each transaction a unique timestamp TS(Ti) and tracks R-timestamp(Q) as the largest timestamp of any transaction that read Q, and W-timestamp(Q) as the largest timestamp of any transaction that wrote Q. Conflicting out-of-order operations cause the transaction to abort and restart. Thomas' Write Rule optimizes this by ignoring obsolete write operations when TS(Ti) < W-timestamp(Q) and TS(Ti) >= R-timestamp(Q) rather than rolling back Ti, allowing greater concurrency via view serializability.
- Multi-Version Concurrency Control (MVCC): Maintains multiple physical timestamped versions of each data item upon modification. Readers access the appropriate historical snapshot version valid at their transaction start time without acquiring read locks, ensuring readers never block writers and writers never block readers.

### Crash Recovery, WAL, Checkpoints & ARIES
- Steal and No-Force Buffer Policies:
  - Steal vs. No-Steal: A Steal policy allows the buffer manager to flush dirty pages modified by uncommitted transactions to disk when memory is needed, which requires Undo logging to reverse uncommitted changes on crash.
  - Force vs. No-Force: A No-Force policy does not require all modified buffer pages to be forced to disk synchronously at transaction commit time, providing fast commits and requiring Redo logging to reapply committed changes on crash.
- Write-Ahead Logging (WAL): The fundamental rule of database recovery stating that before any modified database page is written to disk and before a transaction is marked committed, the corresponding log records containing the old value for Undo info and new value for Redo info must first be flushed to stable storage.
- Checkpoints: Periodically, the DBMS performs a checkpoint by flushing dirty buffer pool pages and log records to disk and writing a CHECKPOINT record in the log listing active transactions and dirty page tables. This bounds how far back the recovery manager must scan the log after a crash, drastically reducing recovery time.
- ARIES Recovery Algorithm: The industry-standard Steal and No-Force database recovery algorithm based on Write-Ahead Logging, operating in three sequential phases after a crash:
  1. Analysis Phase: Scans the log forward from the most recent checkpoint to identify all transactions that were active or losers at the time of the crash and all dirty pages in the buffer pool.
  2. Redo Phase: Re-executes and repeats history by scanning forward from the smallest RecLSN among dirty pages and reapplying all logged updates, both committed and uncommitted, to bring the database back to its exact state at the moment of the crash.
  3. Undo Phase: Scans backward from the end of the log, undoing all operations of uncommitted loser transactions in reverse chronological order and writing Compensation Log Records so that recovery remains idempotent even if another crash occurs during recovery.