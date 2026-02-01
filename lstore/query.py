from lstore.table import Table, Record
from lstore.index import Index


class Query:
    """
    # Creates a Query object that can perform different queries on the specified table 
    Queries that fail must return False
    Queries that succeed should return the result or True
    Any query that crashes (due to exceptions) should return False
    """
    def __init__(self, table):
        self.table = table
        pass

    
    """
    # internal Method
    # Read a record with specified RID
    # Returns True upon succesful deletion
    # Return False if record doesn't exist or is locked due to 2PL
    """
    def delete(self, primary_key):
        location = self.table.index.locate(self.table.key, primary_key)
        if location == False:
            return False
        new_record = self.table.delete(location)
        if new_record is None:
            return False
        return True
        
    
    
    """
    # Insert a record with specified columns
    # Return True upon succesful insertion
    # Returns False if insert fails for whatever reason
    """
    def insert(self, *columns):
        schema_encoding = '0' * self.table.num_columns
        if len(columns) != self.table.num_columns:
            return False
        new_rec = self.table.insert(list(columns))
        if new_rec is None:
            return False
        return True
        

    
    """
    # Read matching record with specified search key
    # :param search_key: the value you want to search based on
    # :param search_key_index: the column index you want to search based on
    # :param projected_columns_index: what columns to return. array of 1 or 0 values.
    # Returns a list of Record objects upon success
    # Returns False if record locked by TPL
    # Assume that select will never be called on a key that doesn't exist
    """
    def select(self, search_key, search_key_index, projected_columns_index):
        values = list()
        location = self.table.index.locate(search_key_index, search_key)
        if location == False:
            return False
        for rid in location:
            rec = self.table.page_directory.get(rid)
            projected_columns = []
            for i in range(len(rec.columns)):
                if projected_columns_index[i] == 1:
                    projected_columns.append(rec.columns[i])
                else:
                     projected_columns.append(None)
            projected_record = Record(rec.rid, rec.key, projected_columns)
            values.append(projected_record)
        return values

    
    """
    # Read matching record with specified search key
    # :param search_key: the value you want to search based on
    # :param search_key_index: the column index you want to search based on
    # :param projected_columns_index: what columns to return. array of 1 or 0 values.
    # :param relative_version: the relative version of the record you need to retreive.
    # Returns a list of Record objects upon success
    # Returns False if record locked by TPL
    # Assume that select will never be called on a key that doesn't exist
    """
    def select_version(self, search_key, search_key_index, projected_columns_index, relative_version):
        pass

    
    """
    # Update a record with specified key and columns
    # Returns True if update is succesful
    # Returns False if no records exist with given key or if the target record cannot be accessed due to 2PL locking
    """
    def update(self, primary_key, *columns):
        schema_encoding = ''
        if len(columns) != self.table.num_columns:
            return False
        location = self.table.index.locate(self.table.key, primary_key)
        if location == False:
            return False
        #may modify checking if location exists based on index.locate() implementation
        rec = self.table.page_directory.get(location)
        for col in range(len(columns)):
            if columns[col] is not None:
                rec.columns[col] = columns[col]
                schema_encoding += '1'
            else:
                schema_encoding += '0'
        return True
        
        
        

    
    """
    :param start_range: int         # Start of the key range to aggregate 
    :param end_range: int           # End of the key range to aggregate 
    :param aggregate_columns: int  # Index of desired column to aggregate
    # this function is only called on the primary key.
    # Returns the summation of the given range upon success
    # Returns False if no record exists in the given range
    """
    def sum(self, start_range, end_range, aggregate_column_index):
        locations = self.table.index.locate_range(start_range, end_range, self.table.key)
        if locations == False or []:
            return False
        total = 0
        for rid in locations:
            rec = self.table.page_directory.get(rid)
            total += rec.columns[aggregate_column_index]
        return total

    
    """
    :param start_range: int         # Start of the key range to aggregate 
    :param end_range: int           # End of the key range to aggregate 
    :param aggregate_columns: int  # Index of desired column to aggregate
    :param relative_version: the relative version of the record you need to retreive.
    # this function is only called on the primary key.
    # Returns the summation of the given range upon success
    # Returns False if no record exists in the given range
    """
    def sum_version(self, start_range, end_range, aggregate_column_index, relative_version):
        pass

    
    """
    incremenets one column of the record
    this implementation should work if your select and update queries already work
    :param key: the primary of key of the record to increment
    :param column: the column to increment
    # Returns True is increment is successful
    # Returns False if no record matches key or if target record is locked by 2PL.
    """
    def increment(self, key, column):
        r = self.select(key, self.table.key, [1] * self.table.num_columns)[0]
        if r is not False:
            updated_columns = [None] * self.table.num_columns
            updated_columns[column] = r[column] + 1
            u = self.update(key, *updated_columns)
            return u
        return False
