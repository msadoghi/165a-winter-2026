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
        if location == []: return False
        rec = self.table.page_directory.get(location[0])
        if rec is None: return False #finds record in page directory, if not found return False

        idx = self.table.index.indices[self.table.key]
        val = rec.columns[self.table.key]
        lst = idx.get(val) #getting access to indices to remove record from there as well

        if lst:
            try: lst.remove(location[0])
            except ValueError: pass
            if not lst: del idx[val] #completely removes record from indices
        pr = rec.page_range
        current_rid = pr.read_base_indirection(rec.page_idx, rec.record_idx)

        while current_rid != 0:
            tail_rec = self.table.page_directory.get(current_rid)
            if tail_rec is None:
                break

            next_rid = tail_rec.page_range.read_tail_indirection(
                tail_rec.page_idx,
                tail_rec.record_idx
            )

            self.table.page_directory[current_rid] = None
            current_rid = next_rid

        # remove base record last
        self.table.page_directory[location[0]] = None

        return True
        
        
    
    
    """
    # Insert a record with specified columns
    # Return True upon succesful insertion
    # Returns False if insert fails for whatever reason
    """
    def insert(self, *columns):
        schema_encoding = '0' * self.table.num_columns #not using schema for now
        if len(columns) != self.table.num_columns: return False
        try: new_rid = self.table.insert(list(columns))
        except Exception as e:
            print("Insert failed:", e)
            return False #checks if insert fails, if it does return False
        
        key_col = self.table.key
        key_val = columns[key_col]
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
    def get_latest_record(self, rid):
        base_rec = self.table.page_directory.get(rid)

        pr = base_rec.page_range
        indirection = pr.read_base_indirection(base_rec.page_idx, base_rec.record_idx)

        if indirection == 0:
            return base_rec
        else:
            return self.table.page_directory.get(indirection)
    
    def get_version_columns(self, rid, version):
        base_rec = self.table.page_directory.get(rid)
        pr = base_rec.page_range

        # Start at the latest version
        current_rid = pr.read_base_indirection(base_rec.page_idx, base_rec.record_idx)
        
        # No tail? return base columns
        if current_rid == 0:
            return base_rec.columns.copy()

        # Build chain: latest tail -> ... -> base
        chain = []
        visited = set()
        while current_rid != 0:
            if current_rid in visited:
                break
            visited.add(current_rid)

            tail_rec = self.table.page_directory.get(current_rid)
            if tail_rec is None:
                break

            chain.append(tail_rec)
            tpr = tail_rec.page_range
            current_rid = tpr.read_tail_indirection(tail_rec.page_idx, tail_rec.record_idx)

        # Always include base at the end
        chain.append(base_rec)

        # chain[0] = latest tail, chain[-1] = base
        # Determine which version to pick
        index = 0 if version is None or version == -1 else abs(version) - 1
        if index >= len(chain):
            index = len(chain) - 1  # clamp to base if requested version too old

        # Merge columns from oldest → selected version (so older None values don't overwrite)
        selected_rec = chain[index]
        res_cols = selected_rec.columns.copy()
        for older_rec in reversed(chain[index + 1:]):  # merge older updates
            for i, val in enumerate(older_rec.columns):
                if val is not None:
                    res_cols[i] = val

        return res_cols

    def select(self, search_key, search_key_index, projected_columns_index, version=-1):
        if len(projected_columns_index) != self.table.num_columns: return False
        values = list() #list to hold the records with projected columns
        locations = self.table.index.locate(search_key_index, search_key)
        if locations == []: return False #checks if locate function returns an empty list, if it does return False

        for rid in locations:
            columns = self.get_version_columns(rid, version)
            #sets an iteration if there is more than one record and retrieves rid from page directory

            projected_columns = [
                columns[i] if projected_columns_index[i] == 1 else None
                for i in range(len(columns))
            ] #creates a new record with projected columns and adds to values
        
            rec_obj = self.table.page_directory.get(rid)
            projected_rec = Record(rid, rec_obj.key, projected_columns)
            projected_rec.page_range = rec_obj.page_range
            projected_rec.page_idx = rec_obj.page_idx
            projected_rec.record_idx = rec_obj.record_idx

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
            return False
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

        location = self.table.index.locate(self.table.key, primary_key)
        if not location:
            return False

        for rid in location:
            base_rec = self.table.page_directory[rid]
            pr = base_rec.page_range

            latest_cols = self.get_version_columns(rid, version=-1)
            new_cols = latest_cols.copy()

            for col_idx, val in enumerate(columns):
                if val is not None:
                    new_cols[col_idx] = val
                    schema_encoding += '1'
                else:
                    schema_encoding += '0'

            # write tail record
            tail_rid = pr.write_tail(
                rid,
                int(time.time()),
                schema_encoding,
                new_cols
            )

            # create tail record object
            tail_page_idx = len(pr.tail_pages) - 1
            tail_record_idx = pr.tail_pages[-1][RID_COLUMN].num_records - 1
            tail_record = Record(tail_rid, primary_key, new_cols.copy())

            tail_record.page_range = pr
            tail_record.page_idx = tail_page_idx
            tail_record.record_idx = tail_record_idx

            self.table.page_directory[tail_rid] = tail_record

            # update base indirection
            pr.write_base_indirection(base_rec.page_idx, base_rec.record_idx, tail_rid)

        return True
        
        
        

    
    """
    :param start_range: int         # Start of the key range to aggregate 
    :param end_range: int           # End of the key range to aggregate 
    :param aggregate_columns: int  # Index of desired column to aggregate
    # this function is only called on the primary key.
    # Returns the summation of the given range upon success
    # Returns False if no record exists in the given range
    """
    def sum(self, start_range, end_range, aggregate_column_index, version=-1):
        locations = self.table.index.locate_range(start_range, end_range, self.table.key)
        if not locations:
            return 0

        total = 0
        for rid in locations:
            cols = self.get_version_columns(rid, version)
            if cols is None:
                continue
            total += cols[aggregate_column_index]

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
        return self.sum(start_range, end_range, aggregate_column_index, version=relative_version)

    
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

