class Page:

    def __init__(self):
        """
        Page Size: 4096 bytes
        Record Size: 8 bytes (64-bit integer)
        Capacity: 512 records per page
        """
        self.num_records = 0
        self.data = bytearray(4096)
        self.max_records = 512  # 4096 bytes / 8 bytes (64-bit integer)

    def has_capacity(self):
        """
        Check if page has space for another record
        """
        return self.num_records < self.max_records

    def write(self, value):
        """
        Append 8 bytes (64-bit integer) to the page
        """
        # Check capacity
        if not self.has_capacity():
            return False

        # Calculate offset
        offset = self.num_records * 8
        # Convert integer to bytes and write to data
        self.data[offset : offset + 8] = value.to_bytes(8, byteorder="little", signed=True)

        # Increment record count
        self.num_records += 1

        return True

    def read(self, index):
        """
        Read 8 bytes (64-bit integer) from the page at the given index
        """
        # Check index bounds
        if index < 0 or index >= self.num_records:
            return None

        # Calculate offset
        offset = index * 8
        # Read bytes and convert to integer
        value = int.from_bytes(self.data[offset : offset + 8], byteorder="little", signed=True)

        return value

    def update(self, index, value):
        """
        Update 8 bytes (64-bit integer) at the given index on the page
        """
        # Check index bounds
        if index < 0 or index >= self.num_records:
            return False

        # Calculate offset
        offset = index * 8
        # Convert integer to bytes and write to data
        self.data[offset : offset + 8] = value.to_bytes(8, byteorder="little", signed=True)

        return True
