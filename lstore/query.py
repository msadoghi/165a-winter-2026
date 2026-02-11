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
    # Find RIDs for a value on a column
    """
    def locate_rids(self, column_index, value):
        index_dict = self.table.index.indices[column_index]
        if index_dict is not None:
            return self.table.index.locate(column_index, value)

        # Linear Scan (fallback when no index exists)
        rids = []
        for page_range in self.table.page_ranges:
            for base_page_set in page_range["base_pages"]:
                key_page = base_page_set[4 + column_index]
                rid_page = base_page_set[1]
                
                # For each record
                for offset in range(key_page.num_records):
                    # Check for matching value
                    if key_page.read(offset) == value:
                        # Read RID
                        rid = rid_page.read(offset)
                        # Don't add deleted records
                        if rid != -1:
                            rids.append(rid)
        return rids

    
    """
    # Find RIDs for values in a range on a column
    """
    def locate_rids_range(self, column_index, start_range, end_range):
        index_dict = self.table.index.indices[column_index]
        if index_dict is not None:
            return self.table.index.locate_range(start_range, end_range, column_index)

        # Linear Scan (fallback when no index exists)
        rids = []
        for page_range in self.table.page_ranges:
            for base_page_set in page_range["base_pages"]:
                key_page = base_page_set[4 + column_index]
                rid_page = base_page_set[1]
                
                # For each record
                for offset in range(key_page.num_records):
                    # Check value in range
                    key_val = key_page.read(offset)
                    if start_range <= key_val <= end_range:
                        # Read RID
                        rid = rid_page.read(offset)
                        # Don't add deleted records
                        if rid != -1:
                            rids.append(rid)
        return rids

    
    """
    # internal Method
    # Delete a record with specified primary key
    # Returns True upon succesful deletion
    # Return False if record doesn't exist or is locked due to 2PL
    """
    def delete(self, primary_key):
        try:
            # Find RID using primary key
            rids = self.locate_rids(self.table.key, primary_key)
            
            # If no RID found, record doesn't exist
            if not rids:
                return False
            
            # Delete the first matching record (primary key should be unique)
            rid = rids[0]
            record_data = self.table.read_record(rid)
            if record_data is None:
                return False

            user_columns = record_data[4:] # ehsaan: added some handling and fixed the order.
            
            result = self.table.delete_record(rid)
            if not result:
                return False

            self.table.index.remove_from_index(rid, user_columns)
            
            return result
        
        except Exception as e:
            # Return False on any exception
            return False
    
    
    """
    # Insert a record with specified columns
    # Return True upon succesful insertion
    # Returns False if insert fails for whatever reason
    """
    def insert(self, *columns):
        try:
            # Validate that we have the correct number of columns
            if len(columns) != self.table.num_columns:
                return False
            
            # Convert tuple to list
            columns_list = list(columns)
            
            # Insert base record into table and get RID
            rid = self.table.insert_base_record(columns_list)
            
            # Check if insertion was successful
            if rid is None:
                return False
            
            # Update index
            self.table.index.add_to_index(rid, columns_list)
            
            return True
        
        except Exception as e:
            # Return False on any exception
            return False

    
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
        if len(projected_columns_index) != self.table.num_columns: # ehsaan: some handling
            return False
        try:
            # Find matching RIDs
            rids = self.locate_rids(search_key_index, search_key)
            if not rids:
                return []
            
            records = []
            for rid in rids:
                # Read the record data
                record_data = self.table.read_record(rid)
                if record_data is None:
                    continue
                
                # Extract user columns
                user_columns = record_data[4:]
                
                # Only keep projected columns
                projected = []
                for i, flag in enumerate(projected_columns_index):
                    if flag == 1:
                        projected.append(user_columns[i])
                    else:
                        projected.append(None)
                
                # Create Record (RID, primary key, projected columns)
                primary_key = user_columns[self.table.key]
                records.append(Record(rid, primary_key, projected))
            
            # Return list of Record objects
            return records
        
        except Exception:
            return False

    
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
        if len(projected_columns_index) != self.table.num_columns: # ehsaan: some handling
            return False
        try:
            # Find matching RIDs
            rids = self.locate_rids(search_key_index, search_key)
            if not rids:
                return []
            
            records = []
            for rid in rids:
                # Read the record data of the specified version
                record_data = self.table.read_record(rid, relative_version)
                if record_data is None:
                    continue
                
                # Extract user columns
                user_columns = record_data[4:]
                
                # Only keep projected columns
                projected = []
                for i, flag in enumerate(projected_columns_index):
                    if flag == 1:
                        projected.append(user_columns[i])
                    else:
                        projected.append(None)
                
                # Create Record (RID, primary key, projected columns)
                primary_key = user_columns[self.table.key]
                records.append(Record(rid, primary_key, projected))
            
            # Return list of Record objects
            return records
        
        except Exception:
            return False

    
    def select_range(self, start_range, end_range, column_index, projected_columns_index):
        if len(projected_columns_index) != self.table.num_columns:
            return False

        try:
            # get rids in range
            rids = self.locate_rids_range(column_index, start_range, end_range)

            if not rids:
                return []

            records = []

            for rid in rids:
                record_data = self.table.read_record(rid)
                if record_data is None:
                    continue

                user_columns = record_data[4:]

                projected = []
                for i, flag in enumerate(projected_columns_index):
                    if flag == 1:
                        projected.append(user_columns[i])
                    else:
                        projected.append(None)

                primary_key = user_columns[self.table.key]
                records.append(Record(rid, primary_key, projected))

            return records

        except Exception:
            return False

    def count_range(self, start_range, end_range, column_index):
        try:
            #get rids in range
            rids = self.locate_rids_range(column_index, start_range, end_range)
            if not rids:
                return 0
            return len(rids)
        except Exception:
            return False

    def min(self, start_range, end_range, column_index):
        try:
            #get rids in range
            rids = self.locate_rids_range(self.table.key, start_range, end_range)
            if not rids:
                return False

            min_value = None

            for rid in rids:
                record_data = self.table.read_record(rid)
                if record_data is None:
                    continue

                value = record_data[4 + column_index]

                if min_value is None or value < min_value:
                    min_value = value

            return min_value

        except Exception:
            return False

    def max(self, start_range, end_range, column_index):
        try:
            #get rids in range
            rids = self.locate_rids_range(self.table.key, start_range, end_range)
            if not rids:
                return False

            max_value = None

            for rid in rids:
                record_data = self.table.read_record(rid)
                if record_data is None:
                    continue

                value = record_data[4 + column_index]

                if max_value is None or value > max_value:
                    max_value = value

            return max_value

        except Exception:
            return False

    def avg(self, start_range, end_range, column_index):
        try:
            #get rids in range
            rids = self.locate_rids_range(self.table.key, start_range, end_range)
            if not rids:
                return False

            total = 0
            count = 0

            for rid in rids:
                record_data = self.table.read_record(rid)
                if record_data is None:
                    continue

                total += record_data[4 + column_index]
                count += 1

            if count == 0:
                return False

            return total // count

        except Exception:
            return False


    
    """
    # Update a record with specified key and columns
    # Returns True if update is succesful
    # Returns False if no records exist with given key or if the target record cannot be accessed due to 2PL locking
    """
    def update(self, primary_key, *columns):
        try:
            # Check if a change was actually made 
            if all(col is None for col in columns):
                return False

            # Validate that we have the correct number of columns
            if len(columns) != self.table.num_columns:
                return False
            
            # Convert tuple to list
            columns_list = list(columns)

            # Disallow primary key updates - bug FIXED; ehsaan
            if columns_list[self.table.key] is not None:
                return False
            
            # Find matching RIDs
            rids = self.locate_rids(self.table.key, primary_key)
            if not rids:
                return False
            
            # Update the first matching record (primary key should be unique)
            rid = rids[0]
            old_record = self.table.read_record(rid)
            if old_record is None:
                return False
            old_user_columns = old_record[4:]


            # Build new user columns using provided updates
            new_user_columns = old_user_columns[:]
            for i, value in enumerate(columns_list):
                if value is not None:
                    new_user_columns[i] = value

            result = self.table.update_record(rid, columns_list)
            if not result:
                return False

            # Update index entries to reflect latest values
            self.table.index.remove_from_index(rid, old_user_columns)
            self.table.index.add_to_index(rid, new_user_columns)

            return True
        
        except Exception:
            return False

    
    """
    :param start_range: int         # Start of the key range to aggregate 
    :param end_range: int           # End of the key range to aggregate 
    :param aggregate_columns: int  # Index of desired column to aggregate
    # this function is only called on the primary key.
    # Returns the summation of the given range upon success
    # Returns False if no record exists in the given range
    """
    def sum(self, start_range, end_range, aggregate_column_index):
        try:
            # Find matching RIDs in range
            rids = self.locate_rids_range(self.table.key, start_range, end_range)
            if not rids:
                return False
            
            # Initialize total sum
            total_sum = 0

            # Iterate through all matching RIDs
            for rid in rids:
                # Read the record data
                record_data = self.table.read_record(rid)
                if record_data is None:
                    continue
                
                # Extract the column's value
                col_value = record_data[4 + aggregate_column_index]
                
                # Add value to total sum
                total_sum += col_value
            
            # Return the total sum
            return total_sum
        
        except Exception:
            return False

    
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
        try:
            # Find matching RIDs in range
            rids = self.locate_rids_range(self.table.key, start_range, end_range)
            if not rids:
                return False
            
            # Initialize total sum
            total_sum = 0

            # Iterate through all matching RIDs
            for rid in rids:
                # Read the record data at the specified version
                record_data = self.table.read_record(rid, relative_version)
                if record_data is None:
                    continue
                
                # Extract the column's value
                col_value = record_data[4 + aggregate_column_index]
                
                # Add value to total sum
                total_sum += col_value
            
            # Return the total sum
            return total_sum
        
        except Exception:
            return False


    
    """
    incremenets one column of the record
    this implementation should work if your select and update queries already work
    :param key: the primary of key of the record to increment
    :param column: the column to increment
    # Returns True is increment is successful
    # Returns False if no record matches key or if target record is locked by 2PL.
    """
    def increment(self, key, column):
        records = self.select(key, self.table.key, [1] * self.table.num_columns)
        if not records:
            return False # protection added -- Ehsaan done here

        r = records[0]
        if r is not False:
            updated_columns = [None] * self.table.num_columns
            updated_columns[column] = r.columns[column] + 1
            u = self.update(key, *updated_columns)
            return u
        return False
