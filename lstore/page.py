from lstore import config

class Page:

    def __init__(self):
        """
        Page Size: 4096 bytes (from config.PAGE_SIZE)
        Record Size: 8 bytes (from config.RECORD_SIZE)
        Capacity: 512 records per page (from config.PAGE_CAPACITY)
        """
        self.num_records = 0
        self.data = bytearray(4096)
        self.max_records = config.PAGE_CAPACITY

    def has_capacity(self):
        """
        Check if page has space for another record
        """
        return self.num_records < self.max_records

    def write(self, value):
        """
        Append one record to the page
        """
        # Check capacity
        if not self.has_capacity():
            return False

        # Calculate offset in bytes
        offset = self.num_records * config.RECORD_SIZE
        # Convert integer to bytes and write to data
        self.data[offset : offset + config.RECORD_SIZE] = value.to_bytes(config.RECORD_SIZE, byteorder="little", signed=True)

        # Increment record count
        self.num_records += 1

        return True

    def read(self, index):
        """
        Read one record from the page at the given index
        """
        # Check index bounds
        if index < 0 or index >= self.num_records:
            return None

        # Calculate offset in bytes
        offset = index * config.RECORD_SIZE
        # Read bytes and convert to integer
        value = int.from_bytes(self.data[offset : offset + config.RECORD_SIZE], byteorder="little", signed=True)

        return value

    def update(self, index, value):
        """
        Update one record at the given index on the page
        """
        # Check index bounds
        if index < 0 or index >= self.num_records:
            return False

        # Calculate offset in bytes
        offset = index * config.RECORD_SIZE
        # Convert integer to bytes and write to data
        self.data[offset : offset + config.RECORD_SIZE] = value.to_bytes(config.RECORD_SIZE, byteorder="little", signed=True)

        return True
