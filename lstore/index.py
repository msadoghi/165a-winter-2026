"""
A data strucutre holding indices for various columns of a table. Key column should be indexd by default, other columns can be indexed through this object. Indices are usually B-Trees, but other data structures can be used as well.
"""

class Index:

    def __init__(self, table):
        # One index for each table. All our empty initially.
        self.table = table
        self.indices = [None] *  table.num_columns
        self.create_index(table.key)

    """
    # returns the location of all records with the given value on column "column"
    """

    def locate(self, column, value):
        index_dict = self.indices[column]
        if index_dict is None:
            return[]
        location= index_dict.get(value)
        if location is None:
            return[]
        return list(location)

    """
    # Returns the RIDs of all records with values in column "column" between "begin" and "end"
    """

    def locate_range(self, begin, end, column):
        index_dict = self.indices[column]
        if index_dict is None:
            return[]
        
        if begin > end:
            temp = end
            end = begin
            begin = temp
        
        location= []
        for pair in index_dict.items():
            value = pair[0]
            rid_set = pair[1]
            if value <= end:
                if value >= begin:
                    for rid in rid_set:
                        location.append(rid)
        return location
    
    #add to index when new entry added
    def add_to_index(self, rid, column_list):
        for col in range(len(self.indices)):
            index_dict = self.indices[col]
            if index_dict is None:
                continue
            value = column_list[col]
            if value not in index_dict:
                index_dict[value] = {rid}
            else:
                index_dict[value].add(rid)
    #remove from index when old entry remove
    def remove_from_index(self, rid, column_list):
        for col in range(len(self.indices)):
            index_dict = self.indices[col]
            if index_dict is None:
                continue
            value = column_list[col]
            if value not in index_dict:
                continue
            else:
                index_dict[value].discard(rid)
            if len(index_dict[value])==0:
                del index_dict[value]

    def update_existed_index(self,rid,old_column_list,new_column_list):
        for col in range(len(self.indices)):
            index_dict = self.indices[col]
            if index_dict is None:
                continue
            old_value = old_column_list[col]
            new_value = new_column_list[col]
            if old_value == new_value:
                continue
            if old_value not in index_dict:
                if new_value not in index_dict:
                    index_dict[new_value] = {rid}
                else:
                    index_dict[new_value].add(rid)
            else:
                index_dict[old_value].discard(rid)
                if len(index_dict[old_value])==0:
                    del index_dict[old_value]
                if new_value not in index_dict:
                    index_dict[new_value] = {rid}
                else:
                    index_dict[new_value].add(rid)
                





    """
    # optional: Create index on specific column
    """

    def create_index(self, column_number):
        if self.indices[column_number] is not None:
            return
        
        self.indices[column_number]={}
        


    """
    # optional: Drop index of specific column
    """

    def drop_index(self, column_number):
        if self.indices[column_number] is not None:
            self.indice[column_number]= None
