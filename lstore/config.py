"""
Configuration constants
"""

PAGE_SIZE = 4096            # Physical page size in bytes
RECORD_SIZE = 8             # Size of one value (64-bit integer) in bytes

PAGE_CAPACITY = PAGE_SIZE // RECORD_SIZE  # 512 max records per page

PAGE_SETS_PER_RANGE = 16    # Number of base page sets per range
                            # 4096 * 16 = 64k bytes per page range