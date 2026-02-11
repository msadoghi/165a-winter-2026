"""
A data strucutre holding indices for various columns of a table. 
Key column should be indexd by default, other columns can be indexed through this object. 
Indices are usually B-Trees, but other data structures can be used as well.
"""
# Barah's edited version

import bisect
class Index:

    def __init__(self, table):
        # One index for each table. All are empty initially. example 4 columns [None,None,None,None]
        self.indices = [None] * table.num_columns
        self.table = table
        # index the key column
        self.indices[table.key] = {}

    def locate(self, column, value):
        # returns the location of all records with the given value on column "column"
        # if self.indices[column] is not None means it's been indexed
        if self.indices[column] is not None:
            # return value of column from index
            return self.indices[column].get(value, [])
        else:
            # No index exists - need to scan all records
            matching_rids = []
            
            for rid, record in self.table.page_directory.items():
                # Only check base records (tail records shouldn't be in locate results)
                if hasattr(record, 'page_range') and record.page_range:
                    # This is a base record
                    # For locate, we should check the base record value
                    # (locate finds records by their original key/indexed value)
                    columns = record.columns
                    if column < len(columns) and columns[column] == value:
                        matching_rids.append(rid)
            
        return matching_rids

    def locate_range(self, begin, end, column):
        # Returns the RIDs of all records with values in column "column" between "begin" and "end"
        if self.indices[column] is not None:
            # sort keys to reduce time complexity->issue this will keep sorting everytime the function is called
            sorted_keys = sorted(self.indices[column].keys())
            # Binary search for start and end positions
            start = bisect.bisect_left(sorted_keys, begin)
            end= bisect.bisect_right(sorted_keys, end)

            result = []
            for value in sorted_keys[start:end]:
                result += self.indices[column][value]

            return result
        else:
            return []
    """
    # optional: Create index on specific column
    """

        sorted_keys = self.sorted_keys_tracker[column]
        # Binary search for start and end positions
        start = bisect.bisect_left(sorted_keys, begin)
        end= bisect.bisect_right(sorted_keys, end)
        result = []

        for value in sorted_keys[start:end]:
          result += self.indices[column][value]

        return result
