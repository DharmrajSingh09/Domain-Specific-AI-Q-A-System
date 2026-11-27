# Operating Systems Domain Knowledge Base

## 1. Process Synchronization, Race Conditions, and Critical Sections

### Race Conditions and the Critical Section Problem
A race condition occurs when two or more concurrent processes or threads access and manipulate shared data simultaneously, and the final outcome depends on the exact execution interleaving order. A critical section is a code segment where shared resources are accessed; any valid solution must satisfy three strict requirements:
1. Mutual Exclusion: If process i is executing in its critical section, no other processes can be executing in their critical sections.
2. Progress: If no process is executing in its critical section and some wish to enter, only those not in their remainder section can participate in deciding who enters next, and this selection cannot be postponed indefinitely.
3. Bounded Waiting: There must be a bound or limit on the number of times other processes are allowed to enter their critical sections after a process has made a request to enter, before that request is granted, preventing starvation.

### Semaphores and wait() / signal() Operations
A semaphore is an integer synchronization variable accessed only through two atomic operations: wait (or P), which decrements the semaphore value and blocks if the value cannot proceed, and signal (or V), which increments the semaphore value and wakes up a waiting process. Binary semaphores take values 0 and 1 for mutual exclusion, while counting semaphores take non-negative integer values to control access to multiple identical resource instances.

### Mutex vs Binary Semaphore, and Busy Waiting
A Mutex is a locking mechanism with strict thread ownership where only the thread that acquired the lock can release it, whereas a Binary Semaphore is a signaling mechanism with no ownership. Busy waiting occurs when a process continuously loops checking a lock condition, wasting CPU cycles; it is avoided by blocking the process and moving it to a waiting queue associated with the semaphore.

### Classical Synchronization Problems: Producer-Consumer, Readers-Writers, and Dining Philosophers
- Producer-Consumer (Bounded Buffer): Solved using three semaphores: mutex (initialized to 1) for mutual exclusion on buffer access, empty (initialized to N) to count empty buffer slots, and full (initialized to 0) to count filled buffer slots.
- Readers-Writers Problem: Allows multiple concurrent readers to read shared data simultaneously, but requires a writer to have exclusive access, solved using read_count tracking, a mutex for read_count, and a rw_mutex for writer exclusion.
- Dining Philosophers Problem: Five philosophers sitting around a table needing two adjacent chopsticks to eat; deadlock is prevented by allowing at most four philosophers at the table or using asymmetric pickup order.

### Peterson's Solution and Hardware Synchronization
Peterson's Solution is a classic software-based synchronization algorithm for two processes using a boolean flag array and a turn variable. Modern architectures also provide atomic hardware instructions like Test-and-Set and Compare-and-Swap (CAS) executed in a single uninterruptible cycle. Priority inversion—where a high-priority process waits for a lock held by a low-priority process preempted by a medium-priority process—is solved using the Priority Inheritance Protocol. Monitors provide a high-level synchronization construct with implicit mutual exclusion using condition variables.

---

## 2. Deadlocks: Characterization, Graphs, and Avoidance

### The Four Coffman Conditions for Deadlock
A deadlock can occur only if four conditions hold simultaneously:
1. Mutual Exclusion: At least one resource must be held in a non-shareable mode.
2. Hold and Wait: A process must be holding at least one resource and waiting to acquire additional resources held by other processes.
3. No Preemption: Resources cannot be forcibly taken from a process; they can only be released voluntarily.
4. Circular Wait: A closed chain of processes exists such that each process holds one or more resources needed by the next process in the chain.

### Resource Allocation Graphs and Wait-For Graphs
- Resource Allocation Graph (RAG): A directed bipartite graph with process vertices, resource vertices, request edges (P -> R), and assignment edges (R -> P). For single-instance resources, a cycle is both necessary and sufficient for deadlock.
- Wait-For Graph: A simplified directed graph derived from single-instance RAGs by removing resource nodes and connecting processes directly (P_i -> P_j meaning process P_i waits for process P_j). A cycle in a Wait-For Graph directly indicates a deadlock.

### Deadlock Prevention, Avoidance, and the Banker's Algorithm
- Deadlock Prevention: Structurally invalidates at least one of the four Coffman conditions.
- Deadlock Avoidance & Banker's Algorithm: Dynamically checks resource requests using Allocation, Max, Available, and Need matrices to ensure the system remains in a safe state where a safe execution sequence exists.
- Deadlock Detection & Recovery: Allows deadlocks to occur and periodically runs cycle checks on wait-for graphs to recover via process termination or resource preemption.

---

## 3. CPU Scheduling and Algorithms

### Preemptive vs Non-Preemptive Scheduling and Metrics
- Non-Preemptive Scheduling: Once a process is allocated the CPU, it keeps it until it terminates or voluntarily enters a waiting state.
- Preemptive Scheduling: The OS can forcibly interrupt a running process via timer interrupts or higher-priority arrivals.
- Metrics: Turnaround Time equals Completion Time minus Arrival Time. Waiting Time equals Turnaround Time minus Burst Time. Response Time equals First CPU allocation time minus Arrival Time.

### Scheduling Algorithms: FCFS, SJF, SRTF, Round Robin, and Priority
- First-Come, First-Served (FCFS): Executes processes in arrival order, suffering from the Convoy Effect where long CPU-bound jobs delay short I/O-bound jobs.
- Shortest Job First (SJF) & Shortest Remaining Time First (SRTF): Selects the smallest CPU burst, minimizing average waiting time; SRTF is its preemptive version.
- Round Robin (RR): Preemptive algorithm giving each process a fixed time slice (Time Quantum) in a circular queue; large quantums degenerate to FCFS, while small quantums cause excessive context switch overhead.
- Priority Scheduling & Aging: Allocates CPU by priority number; starvation of low-priority processes is solved by Aging, which gradually increases waiting process priorities.
- Multilevel Queue (MLQ) & Multilevel Feedback Queue (MLFQ): MLQ assigns processes permanently to fixed queues, while MLFQ allows dynamic inter-queue movement based on CPU burst behavior.

### Context Switching and Schedulers
A context switch saves the CPU register state, Program Counter, and memory pointers of the running process into its Process Control Block (PCB) and loads the saved state of the next process, representing pure overhead. The Long-Term scheduler controls multiprogramming degrees, the Short-Term scheduler dispatches CPU execution, and the Medium-Term scheduler handles swapping.

---

## 4. Memory Management, Paging, and Virtual Memory

### Logical vs Physical Address and Fragmentation
- Logical vs Physical Address: Logical virtual addresses generated by the CPU are translated at runtime to physical RAM hardware locations by the Memory Management Unit (MMU).
- Internal vs External Fragmentation: Internal fragmentation wastes memory inside fixed-size allocated blocks like pages, while external fragmentation leaves scattered non-contiguous free holes outside blocks. Contiguous allocation uses First Fit, Best Fit, and Worst Fit strategies.

### Paging, Address Translation, and TLB
Paging eliminates external fragmentation by dividing physical memory into fixed-size Frames and logical memory into Pages of the same size. A logical address is split into a Page Number (p) used to index the Page Table to find the Frame Number (f), and a Page Offset (d) that remains unchanged. A Translation Lookaside Buffer (TLB) is a fast associative hardware cache storing recent translations, used to calculate Effective Memory Access Time. Multi-level paging avoids large contiguous page tables, and inverted page tables store one entry per physical frame globally. Segmentation divides programs into variable-sized logical units like code and stack using segment tables.

### Virtual Memory, Demand Paging, and Page Faults
Virtual Memory abstracts physical RAM into a large logical address space backed by disk storage. Demand Paging loads pages lazily only when referenced. A page fault occurs when a process accesses a page with an invalid valid-invalid bit; the MMU traps to the OS kernel, which finds a free frame, reads the page from disk via I/O, updates the page table, and restarts the instruction.

### Page Replacement Algorithms and Thrashing
- FIFO: Evicts the oldest page brought into memory, susceptible to Belady's Anomaly where more frames cause more page faults.
- Optimal (OPT): Evicts the page unused for the longest future period as a theoretical benchmark.
- LRU: Evicts the page unused for the longest past time using temporal locality.
- Second-Chance (Clock) Algorithm: Approximates LRU using circular sweeps and hardware reference bits.
- Thrashing: Occurs when processes lack sufficient frames, causing constant page faults and plummeting CPU utilization, prevented using the Working Set Model based on locality of reference.
- Copy-on-Write (CoW): Shares physical frames between parent and child processes during fork() until a write triggers a page copy.

---

## 5. Threads, IPC, Modes, and Disk Scheduling

### Processes, Threads, and IPC
A process is an independent execution unit with its own virtual address space, while threads are lightweight units within a process sharing code, data, heap, and open files, but maintaining private stacks and registers. User-level threads are managed by user libraries, while kernel-level threads are scheduled by the OS. Inter-Process Communication (IPC) occurs via Shared Memory for zero-copy speed or Message Passing (Pipes, Sockets) synchronized by the kernel.

### System Calls and Dual-Mode Operation
System calls execute a software trap instruction that switches the CPU mode bit from User Mode (1) to Kernel Mode (0), dispatching privileged operations securely via the System Call Table.

### Disk Scheduling Algorithms
Disk scheduling minimizes head seek time using FCFS, SSTF (Shortest Seek Time First), SCAN (elevator algorithm moving back and forth across cylinders), and C-SCAN (moving in one direction only to provide uniform wait times).

### Zombie and Orphan Processes
A zombie process is a terminated child process whose table entry remains because its parent has not read its exit status via wait(), while an orphan process is a running child whose parent terminated, causing it to be adopted by init or systemd (PID 1).