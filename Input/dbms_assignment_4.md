# Assignment - 4
## Database Management Systems

1) Concurrency control coordinates transactions that access the same data at the same time. It aims for a serializable result while allowing safe overlap. A lock manager can use shared locks for reads and exclusive locks for writes. Strict two-phase locking holds write locks until commit or rollback. MVCC gives readers a consistent snapshot and keeps readers from blocking writers in many cases.

Suppose account A starts at 1000. T1 reads 1000 and plans to add 100. T2 also reads 1000 and plans to subtract 50. If T1 writes 1100 and T2 later writes 950, T2 overwrites T1's change: a lost update. An exclusive lock makes one transaction wait, so the second calculation uses the committed value.

A dirty read occurs when T2 reads a value written by T1 before T1 commits. If T1 rolls back, T2 used data that never became valid; isolation prevents the read or gives T2 an older committed version. An inconsistent read occurs when one transaction reads related values at different points during another transaction's update, such as reading one side of a transfer before the debit and the other side after the credit. Serializable execution or a consistent MVCC snapshot keeps the read set coherent.

2) A B+ tree is a balanced index. Internal nodes contain separator keys and child pointers. All data entries or record pointers are in the leaf nodes, and the leaves are linked in key order. Every search reaches a leaf at the same depth. High fan-out keeps the tree shallow, so lookup needs only a few page reads, roughly O(log n).

[Root: separator keys] -> [Internal index pages] -> [Linked leaf pages in key order]

For insertion, find the target leaf and insert in order. If it overflows, split it and copy a separator into its parent; a parent split can continue upward, and a new root may be created. For deletion, remove the entry; if a node becomes too empty, redistribute entries from a neighbor or merge nodes and adjust the parent. For a range query, find the first key once, then follow linked leaves until the range ends. This is more efficient than searching again for every key.

3) A cascading rollback happens when a transaction reads another transaction's uncommitted write. For example:

T1: write(A = 900)
T2: read(A = 900)
T1: abort
T2: abort, because its calculation used T1's undone value

This schedule is not recoverable without cascading aborts. A strict schedule prevents the read: T1 keeps its exclusive lock on A until it commits or aborts. T2 waits. If T1 commits, T2 reads 900; if T1 aborts, T2 reads the restored value. Therefore no transaction reads or overwrites another transaction's uncommitted data.

4) Sequential organization stores records in sequence, often sorted by a key. Hashing applies a hash function to a key to choose a bucket. Their main trade-offs are:

| Feature | Sequential files | Hash files |
| --- | --- | --- |
| Locate one key | Search records or use an index | Compute the bucket from the key |
| Range queries | Efficient when sorted | Usually inefficient |
| Insertions | May require shifting or overflow space | Use an empty bucket or collision handling |
| Example use | Payroll reports ordered by employee ID | Find a student quickly by student ID |

Sequential files suit ordered scans, reports, and range searches. Hash files suit exact-match lookups such as retrieving one student's record.
