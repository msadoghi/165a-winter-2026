PAGE_RECORDS = 512
RECORD_SIZE = 8
PAGE_SIZE = PAGE_RECORDS * RECORD_SIZE # 4096

PAGE_SIZE = 4096
PAGE_RECORDS = 512
RECORD_SIZE = 8

class Page:

    def __init__(self):
        self.num_records = 0
        self.data = bytearray(PAGE_SIZE)

    def has_capacity(self):
        return self.num_records < PAGE_RECORDS

    def write(self, value):
        if value is None or value == '':
            value = 0
        write_start = self.num_records * RECORD_SIZE

        self.data[write_start:write_start + RECORD_SIZE] = int(value).to_bytes(RECORD_SIZE, signed=True)

    def get(self, idx):
        if idx >= self.num_records or idx < 0:
            return 0
        get_start = idx * RECORD_SIZE
        value = self.data[get_start:get_start + RECORD_SIZE]
        if len(value) != RECORD_SIZE:
            return 0
        if all(b==0 for b in value):
            return 0

        return int.from_bytes(value, signed=True)
    
    def update(self, idx, value):
        write_start = idx * RECORD_SIZE
        self.data[write_start:write_start + RECORD_SIZE] = int(value).to_bytes(RECORD_SIZE, signed=True)
