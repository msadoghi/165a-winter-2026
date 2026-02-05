"""
db.py - Database Interface

database operations include:
- Table creation and deletion
- Table registry management
- Startup and shutdown logic
"""

from typing import Dict, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from table import Table
else:
    try:
        from table import Table
    except ImportError:
        Table = None


class Database:
    """
    Database class that manages tables and provides high-level database operations.
    
    This class maintains a registry of all tables in the database and provides
    methods to create and drop tables.
    """
    
    def __init__(self):
        """Initialize the database with an empty table registry."""
        self.tables: Dict[str, 'Table'] = {}  # Maps table name -> Table object
        self._initialized = False
    
    def create(self, name: str, num_columns: int, key_column_index: int) -> bool:
        """
        Create a new table in the database.
        
        Args:
            name: Name of the table to create
            num_columns: Number of columns in the table (all are 64-bit integers)
            key_column_index: Index of the primary key column (0-based)
        
        Returns:
            True if table was created successfully, False if table already exists
        
        Raises:
            ValueError: If parameters are invalid
        """
        # Validate parameters
        if not name or not isinstance(name, str):
            raise ValueError("Table name must be a non-empty string")
        
        if num_columns <= 0:
            raise ValueError("Number of columns must be positive")
        
        if key_column_index < 0 or key_column_index >= num_columns:
            raise ValueError(f"Key column index {key_column_index} must be in range [0, {num_columns})")
        
        # Check if table already exists
        if name in self.tables:
            return False
        
        # Ensure Table class is available
        if Table is None:
            raise ImportError("table.py must be implemented before using Database.create()")
        
        # Create new table instance
        # Note: table.py uses 'key' parameter name, but it's the same as key_column_index
        table = Table(name, num_columns, key_column_index)
        self.tables[name] = table
        
        return True
    
    def drop(self, name: str) -> bool:
        """
        Drop a table from the database.
        
        Args:
            name: Name of the table to drop
        
        Returns:
            True if table was dropped successfully, False if table doesn't exist
        """
        if not name or not isinstance(name, str):
            raise ValueError("Table name must be a non-empty string")
        
        if name not in self.tables:
            return False
        
        # Remove table from registry
        del self.tables[name]
        
        return True
    
    def get_table(self, name: str) -> Optional['Table']:
        """
        Get a table by name.
        
        Args:
            name: Name of the table to retrieve
        
        Returns:
            Table object if exists, None otherwise
        """
        return self.tables.get(name)
    
    def list_tables(self) -> list:
        """
        List all table names in the database.
        
        Returns:
            List of table names
        """
        return list(self.tables.keys())
    
    def startup(self):
        """
        Initialize the database system.
        Called when the database starts up.
        """
        if not self._initialized:
            self.tables = {}
            self._initialized = True
    
    def shutdown(self):
        """
        Clean up the database system.
        Called when the database shuts down.
        """
        # Clear all tables from memory
        self.tables.clear()
        self._initialized = False
    
    def __contains__(self, name: str) -> bool:
        """Check if a table exists in the database."""
        return name in self.tables
    
    def __len__(self) -> int:
        """Return the number of tables in the database."""
        return len(self.tables)


# Global database instance (singleton pattern)
_db_instance: Optional[Database] = None


def get_database() -> Database:
    """
    Get the global database instance (singleton pattern).
    
    Returns:
        The global Database instance
    """
    global _db_instance
    if _db_instance is None:
        _db_instance = Database()
        _db_instance.startup()
    return _db_instance


def create(name: str, num_columns: int, key_column_index: int) -> bool:
    """
    Create a new table in the database.
    
    This is a convenience function that uses the global database instance.
    
    Args:
        name: Name of the table to create
        num_columns: Number of columns in the table
        key_column_index: Index of the primary key column (0-based)
    
    Returns:
        True if table was created successfully, False if table already exists
    """
    db = get_database()
    return db.create(name, num_columns, key_column_index)


def drop(name: str) -> bool:
    """
    Drop a table from the database.
    
    This is a convenience function that uses the global database instance.
    
    Args:
        name: Name of the table to drop
    
    Returns:
        True if table was dropped successfully, False if table doesn't exist
    """
    db = get_database()
    return db.drop(name)


def get_table(name: str) -> Optional['Table']:
    """
    Get a table by name from the global database instance.
    
    Args:
        name: Name of the table to retrieve
    
    Returns:
        Table object if exists, None otherwise
    """
    db = get_database()
    return db.get_table(name)
