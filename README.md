# ECS 165A – Milestone 1: Single-Threaded In-Memory L-Store

**Due Date:** February 10, 2026  
**Submission Method:** Canvas  
**Weight:** 20% of final grade  
**Instructor:** Mohammad Sadoghi  
**TAs:** Dakai Kang, Shaokang Xie

## Project Overview
This project implements a simplified, **single-threaded, in-memory relational database** inspired by the L-Store architecture ([Paper](https://expolab.org/papers/L-Store-SIGMOD-2018.pdf), [Slides](https://expolab.org/papers/L-Store-SIGMOD-2018-Slides.pdf)). The goal of Milestone 1 is to build the foundational components of a database engine that supports basic SQL-like operations while using a column-oriented, versioned storage model.

This milestone focuses on:
- In-memory storage only (no disk persistence)
- Single-threaded execution
- Base and tail record versioning
- Primary-key-based queries
- Columnar storage with lineage tracking

**Think Long-term, Plan Carefully. Be curious, Be creative!**

This codebase will serve as the foundation for Milestones 2 and 3.

---

## L-Store Fundamentals

**Lineage-based Data Store (L-Store)** combines real-time processing of transactional and analytical workloads within a single unified engine. The key innovation is separating the original version of a record (base record) from subsequent updates (tail records), enabling efficient handling of both read-intensive and write-intensive workloads.

### Key Concepts:
- **Base Records**: Original inserted records stored in read-only base pages
- **Tail Records**: Updates appended to tail pages in append-only fashion
- **Columnar Storage**: Each page dedicated to a single column for reduced contention and better compression
- **RID (Record ID)**: Unique identifier assigned once, never changes during record lifecycle
- **Indirection Column**: Points to the latest tail record for each base record
- **Schema Encoding**: Bit vector tracking which columns have been updated
- **Page Ranges**: Virtual partitions of records (e.g., 64K records = 16 base pages of 4K records each)

---

## Core Requirements

The implementation is divided into three major steps:

### (S1) Data Model
- **Column-oriented storage**: One physical page per column (4KB each)
- **Base records**: Original inserts stored in read-only base pages
- **Tail records**: Updates appended to tail pages over time
- **Indirection column**: Tracks the latest version by pointing to the most recent tail record
- **Schema encoding bitmask**: Tracks which columns have been updated (0 = not updated, 1 = updated)
- **RID assignment**: Each record gets a unique RID that never changes
- **Cumulative vs Non-cumulative updates**: 
  - **Cumulative**: Tail records contain latest values for ALL columns
  - **Non-cumulative**: Tail records only contain updated columns (NULL for others)
  - You may choose either approach or experiment with both
- **Record invalidation**: Logical delete by setting RID to special value (physical removal happens during merge in Milestone 2)

### (S2) Bufferpool / Storage Management
- **Fixed-size pages**: Default 4096 bytes (experiment with larger sizes)
- **Page ranges**: Virtual partitions of records
  - Example: 64K records per range = 16 base pages (4K records each)
  - Each page range has multiple tail pages (allocated as needed)
  - Base pages and tail pages periodically merged (Milestone 2)
- **RID (Record ID)**: Assigned once, never changes during lifecycle
- **Page directory**: Maps RID → physical page location for fast retrieval
- **Entirely in-memory**: No disk persistence, no eviction policy needed (yet)

### (S3) Query Interface
The system must support the following operations via **direct function calls** (no SQL parsing):
- **`insert`**: Insert a new record (all columns must have non-NULL values)
- **`select`**: Retrieve records by primary key with column projection
- **`update`**: Update specified columns for a single primary key
- **`delete`**: Logical delete of a record by primary key
- **`sum`**: Aggregate sum of a single column over a range of keys

---

## File Responsibilities & Implementation Details

### `page.py` - Low-level Storage
- Fixed-capacity page abstraction (4096 bytes default)
- Append and read operations
- Columnar storage support
- **Note**: Tail and base pages are identical from hardware perspective

### `table.py` - Core Storage Logic
- Base and tail page management
- RID assignment and page directory implementation
- Schema encoding and indirection handling
- Record invalidation (logical delete)
- Page range management
- Provides logical view of physically stored data
- **All columns are 64-bit integers**

### `index.py` - Indexing
- **Primary key index (REQUIRED)**: Fast key → RID lookup using hash tables or trees
- **Secondary indexes (OPTIONAL)**: Bonus feature
- API: `create_index()` and `drop_index()` (optional for this milestone)
- Critical for acceptable performance

### `query.py` - Query API Layer
- Implements: `insert()`, `select()`, `update()`, `delete()`, `sum()`
- Acts as the interface used by the autograder
- Delegates storage logic to `Table`
- **`select()`**: Returns records matching search key with only projected columns
- **`insert()`**: All columns must have non-NULL values
- **`update()`**: Updates specified columns for a record
- **`delete()`**: Deletes record with specified key
- **`sum()`**: Sums values of selected column over a key range

### `db.py` - Database Interface
- High-level database operations
- **`create()`**: Creates new table (takes name, number of columns, key column index)
- **`drop()`**: Drops specified table
- Startup and shutdown logic
- Table registry management

### `config.py` - Configuration Management
- Centralized configuration and constants
- Page size, column counts, etc.
- Singleton object accessible from all files
- Good practice for organizing configuration options

### `__main__.py` - Entry Point
- **Must run without modification**
- Used by autograder (accounts for 40% of overall grade)
- Do not modify this file

---

## Development Order (Suggested)

1. **Implement `Page` abstraction**: Fixed-size pages with append/read operations
2. **Implement RID and page directory logic**: Mapping from RID to physical location
3. **Implement base record insertion**: Insert records into base pages
4. **Add primary key index**: Hash table or tree for fast lookups
5. **Implement select and update with tail records**: Handle lineage traversal
6. **Implement delete and sum**: Logical deletion and aggregation
7. **End-to-end testing and performance checks**: Ensure execution in seconds, not minutes

---

## Bonus Opportunities (for A+ grade)

Beyond basic requirements, you are encouraged to add:

1. **Indexing functionality**: Both primary AND secondary indexes
2. **Experimental analysis with graphs**: Performance analysis similar to L-Store paper
3. **Extended query capabilities**: Additional operations beyond basic requirements
4. **Performance competition**: Top 3 fastest L-Store implementations receive up to **10% bonus**

---

## Performance Requirements

- **Critical**: All operations must complete in **seconds, not minutes**
- Primary key indexing is **required** for acceptable performance
- Avoid unnecessary lineage traversal when possible
- Experiment with different page sizes and update strategies (cumulative vs non-cumulative)
- Consider hash tables or trees for indexing
- Page directory efficiency is key to performance

---

## Grading & Submission

### Grading Breakdown
- **Autograder**: 100% of grade (40% directly from `__main__.py` execution)
- **Attribution section required**: Each group must explicitly state:
  - Each person's role
  - Percentage of contribution per member
  - In a group of 5, each person expected to contribute **15-20%**
  - **No contribution = grade of 0**

### What to Submit
- All source code (ensure APIs in `db.py`, `query.py`, `table.py`, `index.py` are implemented)
- Attribution section
- Code must run via `__main__.py` without modification
- Submit via Canvas

### Important Notes
1. **Execution time**: Should be in **seconds, not minutes** when running provided testers
2. **Incremental milestones**: Milestones 2 & 3 build on Milestone 1 - missing functionality will affect future milestones
3. **No modifications to `__main__.py`**: Must work with autograder as-is

---

## Policies

### Late Policy
- **10% penalty per late day**
- **Maximum 2 late days accepted**
- After 2 days, homework will not be accepted

### Academic Integrity
- **Zero tolerance** for AI-generated code (e.g., ChatGPT)
- **Zero tolerance** for plagiarism
- Violations result in grade of 0 and report to Office of Student Support and Judicial Affairs
- **You MAY use AI tools** as an assistant to learn and explore concepts
- **You CANNOT** ask AI tools to write code for you
- All submitted code must be **written and understood by the group**
- Check with instructor to confirm your use of AI is allowed

### Course Policy
- Adhere to UC Davis Code of Academic Conduct
- Assess accuracy and validity of external resources yourself
- Critical skill in the age of the Internet

---

## Suggested Group Work Breakdown (5 People)

Recommended role split:
1. **System Architect / Table Lead** – `table.py`, overall design coordination
2. **Storage Engineer** – `page.py`, low-level page storage and management
3. **Index Engineer** – `index.py`, primary key indexing (and secondary if pursuing bonus)
4. **Query Engineer** – `query.py`, query API implementation
5. **Integration & Testing Lead** – `db.py`, `__main__.py`, testing and performance analysis

Each member is expected to contribute approximately **15–20%**.

---

## Milestone Scope & Limitations

**What's included in Milestone 1:**
- In-memory storage only
- Single-threaded execution
- Base and tail record versioning
- Primary key indexing
- Basic query operations (insert, select, update, delete, sum)

**What's NOT included (future milestones):**
- ❌ Disk persistence (Milestone 2)
- ❌ Merge operations (Milestone 2)
- ❌ Concurrency control (Milestone 3)
- ❌ Multi-threaded transaction processing (Milestone 3)
- ❌ Locking mechanisms (Milestone 3)

---

## Additional Resources

- **L-Store Paper**: [SIGMOD 2018](https://expolab.org/papers/L-Store-SIGMOD-2018.pdf)
- **L-Store Slides**: [Presentation](https://expolab.org/papers/L-Store-SIGMOD-2018-Slides.pdf)
- **In-Memory Multi-Version Databases**: General overview paper (consult course materials)

**Disclaimer**: External links serve as convenience and informational purposes only. As a student/developer, it is your responsibility to assess accuracy and validity of any external site.

---

## Changelog

- **v1** (January 1, 2026): Initial posted version
- **v2** (January 23, 2026): Removed duplicated/outdated grading policy, adjusted bonus requirements
- **Updated** (January 27, 2026): Comprehensive README update with all milestone instructions