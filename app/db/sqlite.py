import sqlite3
from typing import Any

from app.config import SQLITE_DB


def init_northwind_db():
    conn = sqlite3.connect(SQLITE_DB)
    cursor = conn.cursor()
    for table in (
        "OrderDetails",
        "Orders",
        "Products",
        "Customers",
        "Employees",
        "Suppliers",
        "Categories",
    ):
        cursor.execute(f"DROP TABLE IF EXISTS {table};")

    cursor.execute(
        "CREATE TABLE Categories (CategoryID INTEGER PRIMARY KEY AUTOINCREMENT, CategoryName TEXT NOT NULL UNIQUE, Description TEXT);"
    )
    cursor.execute(
        "CREATE TABLE Suppliers (SupplierID INTEGER PRIMARY KEY AUTOINCREMENT, CompanyName TEXT NOT NULL, ContactName TEXT, Country TEXT NOT NULL);"
    )
    cursor.execute(
        "CREATE TABLE Employees (EmployeeID INTEGER PRIMARY KEY AUTOINCREMENT, LastName TEXT NOT NULL, FirstName TEXT NOT NULL, Title TEXT, ReportsTo INTEGER, FOREIGN KEY(ReportsTo) REFERENCES Employees(EmployeeID));"
    )
    cursor.execute(
        "CREATE TABLE Customers (CustomerID TEXT PRIMARY KEY, CompanyName TEXT NOT NULL, ContactName TEXT, Country TEXT NOT NULL, City TEXT NOT NULL);"
    )
    cursor.execute(
        "CREATE TABLE Products (ProductID INTEGER PRIMARY KEY AUTOINCREMENT, ProductName TEXT NOT NULL, SupplierID INTEGER, CategoryID INTEGER, UnitPrice REAL NOT NULL, UnitsInStock INTEGER DEFAULT 0, Discontinued INTEGER DEFAULT 0, FOREIGN KEY(SupplierID) REFERENCES Suppliers(SupplierID), FOREIGN KEY(CategoryID) REFERENCES Categories(CategoryID));"
    )
    cursor.execute(
        "CREATE TABLE Orders (OrderID INTEGER PRIMARY KEY AUTOINCREMENT, CustomerID TEXT, EmployeeID INTEGER, OrderDate TEXT NOT NULL, RequiredDate TEXT, ShippedDate TEXT, Freight REAL DEFAULT 0.0, FOREIGN KEY(CustomerID) REFERENCES Customers(CustomerID), FOREIGN KEY(EmployeeID) REFERENCES Employees(EmployeeID));"
    )
    cursor.execute(
        "CREATE TABLE OrderDetails (OrderID INTEGER, ProductID INTEGER, UnitPrice REAL NOT NULL, Quantity INTEGER NOT NULL, Discount REAL NOT NULL DEFAULT 0.0, PRIMARY KEY (OrderID, ProductID), FOREIGN KEY(OrderID) REFERENCES Orders(OrderID), FOREIGN KEY(ProductID) REFERENCES Products(ProductID));"
    )

    cursor.executemany(
        "INSERT INTO Categories VALUES (?, ?, ?)",
        [
            (1, "Beverages", "Soft drinks, coffees, teas, beers, and ales"),
            (2, "Condiments", "Sweet sauces, seasonings"),
            (3, "Confections", "Candies, pastries"),
        ],
    )
    cursor.executemany(
        "INSERT INTO Suppliers VALUES (?, ?, ?, ?)",
        [
            (10, "Exotic Liquids", "Charlotte Cooper", "UK"),
            (20, "Cajun Delights", "Shelley Burke", "USA"),
        ],
    )
    cursor.executemany(
        "INSERT INTO Employees VALUES (?, ?, ?, ?, ?)",
        [
            (1, "Davolio", "Nancy", "Sales Rep", None),
            (2, "Fuller", "Andrew", "VP, Sales", None),
        ],
    )
    cursor.executemany(
        "INSERT INTO Customers VALUES (?, ?, ?, ?, ?)",
        [
            ("ALFKI", "Alfreds Futterkiste", "Maria Anders", "Germany", "Berlin"),
            (
                "ANATR",
                "Ana Trujillo Emparedados",
                "Ana Trujillo",
                "Mexico",
                "México D.F.",
            ),
        ],
    )
    cursor.executemany(
        "INSERT INTO Products VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(501, "Chai", 10, 1, 18.00, 39, 0), (502, "Chang", 10, 1, 19.00, 17, 0)],
    )
    cursor.execute(
        "INSERT INTO Orders VALUES (1001, 'ALFKI', 1, '2025-05-01 10:00:00', '2025-06-01', '2025-05-25', 32.35);"
    )
    cursor.execute(
        "INSERT INTO Orders VALUES (1002, 'ANATR', 2, '2025-05-02 11:00:00', '2025-06-01', '2025-05-26', 12.15);"
    )
    cursor.execute("INSERT INTO OrderDetails VALUES (1001, 501, 18.00, 4, 0.0);")
    cursor.execute("INSERT INTO OrderDetails VALUES (1002, 502, 19.00, 2, 0.0);")
    conn.commit()
    conn.close()


def execute_sqlite(sql: str) -> tuple[list[str], list[Any]]:
    """Runs a read-only SELECT against the SQLite DB and returns (columns, rows)."""
    conn = sqlite3.connect(f"file:{SQLITE_DB}?mode=ro", uri=True)
    cursor = conn.cursor()
    cursor.execute(sql)
    columns = [desc[0] for desc in cursor.description]
    rows = cursor.fetchall()
    conn.close()
    return columns, rows
