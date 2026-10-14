# Assignment - 5
## Database Management Systems

1) A file is a collection of records stored in disk pages. A record contains fields describing one entity; for example, a student record may contain ID, name, and department. The DBMS packs records into fixed-size blocks or pages, which are the usual units transferred between disk and memory.

[File] -> [Disk pages / blocks] -> [Records] -> [Fields]

With fixed-length records, every record has the same size and its address is easy to calculate. Variable-length records save space for optional or differently sized fields, but need delimiters, length fields, or a slot directory. In an unspanned layout, each record fits entirely in one page; this simplifies access but can waste the final part of a page. In a spanned layout, a record may continue on the next page; space is used better, but reading that record may need another page.

The blocking factor is the number of records that fit in one block. For fixed-length records of B bytes in a block of P bytes, an unspanned block holds floor(P / B) records. A file can store records as a heap for fast inserts, in sorted order for sequential and range access, or with an index that maps keys to record locations. The DBMS also tracks free space and record locations so updates and deletions can be managed.

2) Hashing uses a function h(key) to map a search key to a bucket. For example, h(ID) = ID mod 10 maps ID 123 to bucket 3. An exact lookup computes the bucket directly, then checks its records. A good hash function spreads keys evenly; poor distribution creates long collision chains and slows access.

In static hashing, the number of buckets is fixed. If two keys map to the same bucket, collision handling may use separate chaining, an overflow page, or open addressing that probes another slot. The load factor is records divided by available slots; a high load factor usually means more collisions.

Dynamic hashing grows as the file grows. Extendible hashing uses a directory of prefixes and splits a full bucket. Linear hashing splits buckets gradually without a full directory doubling. These methods reduce long overflow chains. Hashing is strong for equality searches, but it does not keep keys in sorted order, so range queries usually need a scan.

[Search key] -> [Hash function] -> [Bucket] -> [Record]

3) RAID means Redundant Array of Independent Disks. A RAID controller combines several drives into one logical storage unit. Striping spreads blocks across drives for speed; mirroring stores copies; parity stores recovery information. RAID can improve performance or survive selected disk failures, depending on the level.

| Level | Layout | Minimum drives | Disk failure tolerance |
| --- | --- | --- | --- |
| RAID 0 | Striping, no redundancy | 2 | None |
| RAID 1 | Mirrored copies | 2 | One drive in a mirror pair |
| RAID 5 | Striping with distributed parity | 3 | One drive |
| RAID 6 | Striping with two parity values | 4 | Two drives |
| RAID 10 | Mirrored pairs, then striped | 4 | One drive per mirror pair |

In RAID 5, parity can be computed with XOR. If one drive fails, the missing block is reconstructed from the remaining data blocks and parity. RAID 6 stores enough parity to recover from two failed drives. RAID 10 combines fast striping with mirror copies but uses about half its raw capacity. RAID 0 has the highest risk because one failed drive can lose the whole array. RAID is not a backup: accidental deletion, malware, and disasters can affect every drive in the array, so separate backups are still needed.
