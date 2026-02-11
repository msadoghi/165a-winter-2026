PAGE_RECORDS = 512
RECORD_SIZE = 8
PAGE_SIZE = PAGE_RECORDS * RECORD_SIZE # 4096

class Page:

    def __init__(self):
        self.num_records = 0
        self.data = bytearray(PAGE_SIZE)

    def has_capacity(self) -> bool:
        return self.num_records < PAGE_RECORDS

    def write(self, value) -> int:
        # sanity check
        if not self.has_capacity():
            raise OverflowError("Page full")
        
        write_start = self.num_records * RECORD_SIZE

        self.data[write_start:write_start + RECORD_SIZE] = int(value).to_bytes(RECORD_SIZE, signed=True)
        self.num_records += 1

        return self.num_records - 1

    def get(self, idx):
        # sanity check
        if idx < 0 or idx >= self.num_records:
            raise IndexError("Invalid index")
        
        get_start = idx * RECORD_SIZE
        value = self.data[get_start:get_start + RECORD_SIZE]

        return int.from_bytes(value, signed=True)
    
    # def update(self, idx, value):
    #     write_start = idx * RECORD_SIZE
    #     self.data[write_start:write_start + RECORD_SIZE] = int(value).to_bytes(RECORD_SIZE, signed=True)

