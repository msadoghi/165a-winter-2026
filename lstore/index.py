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

        #for locate_range sorting
        self.sorted_keys_tracker = [None] * table.num_columns
        self.outdated = [False] * table.num_columns


    def insert(self, rid, value, column):

        if self.indices[column] is None:
            return
        else:
            is_new_key = value not in self.indices[column]
            self.indices[column].setdefault(value, []).append(rid)

        # Rebuild sorted keys for new value
        if is_new_key:
            self.outdated[column] = True

    def remove(self, rid, column, value):

        if self.indices[column] is None:
            return

        values = self.indices[column].get(value, [])
        # handling if given value not in rid
        if rid in values:
          try:
            values.remove(rid)
          except:
            return

        #handling removing index if something is completely deleted
        if not values:
          del self.indices[column][value]
          self.outdated[column] = True

    
    def locate(self, column, value):
        # returns the location of all records with the given value on column "column"
        # if self.indices[column] is not None means it's been indexed
        if self.indices[column] is not None:
            # return value of column
            return self.indices[column].get(value, [])
        else:
            return []

    def locate_range(self, begin, end, column):
        # Returns the RIDs of all records with values in column "column" between "begin" and "end"
        if self.indices[column] is None:
            return []
        if self.sorted_keys_tracker[column] is None or self.outdated[column]:
            self.sorted_keys_tracker[column] = sorted(self.indices[column].keys())
            #reset after sorting
            self.outdated[column] = False

        sorted_keys = self.sorted_keys_tracker[column]
        # Binary search for start and end positions
        start = bisect.bisect_left(sorted_keys, begin)
        end= bisect.bisect_right(sorted_keys, end)
        result = []

        for value in sorted_keys[start:end]:
          result += self.indices[column][value]

        return result
