import time
from lstore.table import Table, Record, PageRange, RID_COLUMN, INDIRECTION_COLUMN, TIMESTAMP_COLUMN, SCHEMA_ENCODING_COLUMN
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


    
    """
    # internal Method
    # Read a record with specified RID
    # Returns True upon succesful deletion
    # Return False if record doesn't exist or is locked due to 2PL
    """
    def delete(self, primary_key):
        location = self.table.index.locate(self.table.key, primary_key)
        if not location:
            return [] #checks if record exists
        self.update(primary_key, *([None] * self.table.num_columns)) # append tombstone tail record
        return True
            
        
    
    
    """
    # Insert a record with specified columns
    # Return True upon succesful insertion
    # Returns False if insert fails for whatever reason
    """
    def insert(self, *columns):
        schema_encoding = '0' * self.table.num_columns
        if len(columns) != self.table.num_columns: return False
        key_col = self.table.key
        key_val = columns[key_col]
        if self.table.page_directory.get(key_val) is not None or self.table.page_directory.get(key_val) is not []:
            existing = self.table.index.indices[key_col].get(key_val, [])
            if existing:  # Key already exists!
                return False
        try: new_rid = self.table.insert(list(columns)) #uses table insert for physical insertion
        except Exception as e:
            print("Insert failed:", e)
            return False #checks if insert fails, if it does return False
        
        
        if self.table.index.indices[key_col] is None:
            self.table.index.indices[key_col] = {}
        # if the key column is not indexed, we create an index for it
        idx = self.table.index.indices[key_col]
        idx.setdefault(key_val, []).append(new_rid) #inserts new record into indices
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
    
    def get_version_columns(self, rid, version): #helper for versioning in select and update
        base_rec = self.table.page_directory.get(rid)
        if base_rec is None:
            return None
        pr = base_rec.page_range
        current_rid = pr.read_base_indirection(base_rec.page_idx, base_rec.record_idx)
        #print('current rid:', current_rid)
        if version == -1 or current_rid == 0:
            return base_rec.columns.copy() #if version is -1 and there are no updates, return base columns
        #finds record in page directory and reads indirection to find latest tail record, if no tail record return base columns
        chain = []
        visited = set()
        while current_rid != 0:
            if current_rid in visited:
                break
            visited.add(current_rid) #to prevent potential infinite loops
            tail_rec = self.table.page_directory.get(current_rid)
            if tail_rec is None:
                break
            chain.append(tail_rec)
            tpr = tail_rec.page_range
            current_rid = tpr.read_tail_indirection(tail_rec.page_idx, tail_rec.record_idx)
            #iterates through tail records to find the correct version chain; if no more tail records or if loop is detected, break
        chain.append(base_rec) #chain is now ordered from latest to oldest version
        chain_old = list(reversed(chain))
        if version is None:
            index = len(chain_old) - 1
        elif version <= 0:
            index = len(chain_old) + version
        else:
             index = version
        index = max(0, min(index, len(chain_old) - 1))  # Ensure index is within bounds
        res_cols = chain_old[0].columns.copy()
        for rec in chain_old[1:index + 1]:  # Merge updates from older tail records up to the selected version
            for i, val in enumerate(rec.columns):
                if val is not None:
                    res_cols[i] = val
        selected_rec = chain_old[index]
        
        if (version is None):
            if hasattr(selected_rec, "schema") and selected_rec.schema:
                if set(selected_rec.schema) == {'0'}:
                    return None
        return res_cols #returns the columns for the correct version of the record by merging updates from older tail records

    def select(self, search_key, search_key_index, projected_columns_index, version=None):
        if len(projected_columns_index) != self.table.num_columns: return False
        values = list() #list to hold the records with projected columns
        locations = self.table.index.locate(search_key_index, search_key)
        if locations == []: 
            return [] #checks if locate function returns an empty list, if it does return False

        for rid in locations: #sets an iteration if there is more than one record and retrieves rid from page directory
            columns = self.get_version_columns(rid, version)
            if columns is None:
                continue #if theres a deleted record, skip
            projected_columns = [
                columns[i] if projected_columns_index[i] == 1 else None
                for i in range(len(columns))
            ] #creates a new record with projected columns and adds to values
            rec_obj = self.table.page_directory.get(rid)
            projected_rec = Record(rid, rec_obj.key, projected_columns) #creates a record object for the projected record and adds to values
            values.append(projected_rec)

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
        values = self.select(search_key, search_key_index, projected_columns_index, version=relative_version)
        if not values:
            return []
        return values

    
    """
    # Update a record with specified key and columns
    # Returns True if update is succesful
    # Returns False if no records exist with given key or if the target record cannot be accessed due to 2PL locking
    """
    def update(self, primary_key, *columns):
        schema_encoding = ''
        if len(columns) != self.table.num_columns:
            return False
        key_col = self.table.key
        if columns[key_col] is not None:
            return False
        location = self.table.index.locate(self.table.key, primary_key)
        if not location:
            return []
        #checks to ensure that the number of columns is correct and that the record exists, if not return False
        for rid in location:
            base_rec = self.table.page_directory[rid]
            pr = base_rec.page_range
            latest_cols = self.get_version_columns(rid, version=None)
            new_cols = latest_cols.copy()
            for col_idx, val in enumerate(columns):
                if val is not None:
                    new_cols[col_idx] = val
                    schema_encoding += '1'
                else:
                    schema_encoding += '0'
                #creates a copy of latest columns and updates values given in *columns, as well as schema_encoding
            # add new tail record
            tail_rid = pr.write_tail(
                rid,
                int(time.time()),
                schema_encoding,
                new_cols
            )
            tail_record = Record(tail_rid, primary_key, new_cols.copy())
            tail_record.page_idx = len(pr.tail_pages) - 1
            tail_record.record_idx = pr.tail_pages[-1][RID_COLUMN].num_records - 1
            tail_record.page_range = pr
            tail_record.schema = schema_encoding
            self.table.page_directory[tail_rid] = tail_record
            pr.write_base_indirection(base_rec.page_idx, base_rec.record_idx, tail_rid)
            
            #writes new tail record to page directory and updates base record's indirection to point to new tail record
        return True
        
        
    """
    :param start_range: int         # Start of the key range to aggregate 
    :param end_range: int           # End of the key range to aggregate 
    :param aggregate_columns: int  # Index of desired column to aggregate
    # this function is only called on the primary key.
    # Returns the summation of the given range upon success
    # Returns False if no record exists in the given range
    """
    def sum(self, start_range, end_range, aggregate_column_index, version=None):
        locations = self.table.index.locate_range(start_range, end_range, self.table.key)
        if not locations:
            return 0
        total = 0
        for rid in locations:
            cols = self.get_version_columns(rid, version)
            if cols is None:
                continue
            total += cols[aggregate_column_index]
        #checks if location_range returns any locations; if it does, for each location, get desired version of the record and add given column value to total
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
        total = self.sum(start_range, end_range, aggregate_column_index, version=relative_version)
        if not total:
            return []
        return total

    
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