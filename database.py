### project/database.py
import os
import logging
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# Initialize logging context
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

load_dotenv()

class DatabaseManager:
    def __init__(self):
        # Read parameters from environment file configuration configurations
       # Read parameters from environment file configuration configurations
        db_user = os.getenv("DB_USER")
        db_password = os.getenv("DB_PASSWORD")
        db_host = os.getenv("DB_HOST")  
        db_port = os.getenv("DB_PORT")
        db_name = os.getenv("DB_NAME")
        
        # Guard clause: Fail fast if the critical credentials are missing from the environment
        if not all([db_user, db_password, db_host, db_port, db_name]):
            raise ValueError(
                "CRITICAL INFRASTRUCTURE ERROR: One or more database configuration keys "
                "are completely missing from the loaded environment states. Ensure your "
                "local .env file is fully populated before starting the application."
            )
        # Build standard synchronous connection string url string patterns
        self.connection_url = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
        
        # Enforce execution parameters to avoid transactional deadlocks
        self.engine = create_engine(
            self.connection_url,
            pool_pre_ping=True,  # Automatically check for dead connections
            isolation_level="AUTOCOMMIT"  # Evades implicit transaction locks
        )

    def execute_query(self, sql_string: str) -> list[dict]:
        """Executes a validated SELECT statement and returns a list of dictionaries."""
        with self.engine.connect() as connection:
            result = connection.execute(text(sql_string))
            
            # If the query does not return rows (e.g. DDL statements), return empty list
            if not result.returns_rows:
                return []
                
            # Convert structural database row objects to pristine serializable dictionaries
            return [dict(row._mapping) for row in result.fetchall()]

    def initialize_schema(self):
        """Creates the initial required structural DDL schema architecture layout safely."""
        import time
        from sqlalchemy.exc import OperationalError

        logging.info("Checking database container readiness...")
        
        # Max retry parameters to wait for Postgres to finish booting up
        max_retries = 10
        retry_delay = 3.0
        connected = False

        for i in range(max_retries):
            try:
                # Attempt a lightweight ping test to see if the engine is awake
                with self.engine.connect() as connection:
                    connection.execute(text("SELECT 1;"))
                connected = True
                logging.info("🚀 PostgreSQL container is fully awake and accepting connections!")
                break
            except OperationalError:
                logging.warning(
                    f"⌛ Database container is still booting up... "
                    f"Retrying connection check ({i + 1}/{max_retries}) in {retry_delay}s..."
                )
                time.sleep(retry_delay)

        if not connected:
            logging.critical("❌ Could not establish connection to the PostgreSQL database container. Seeding aborted.")
            return

        logging.info("Initializing classicmodels relational schema definitions...")
        
        ddl_script = """
        DROP TABLE IF EXISTS orderdetails CASCADE;
        DROP TABLE IF EXISTS orders CASCADE;
        DROP TABLE IF EXISTS payments CASCADE;
        DROP TABLE IF EXISTS customers CASCADE;
        DROP TABLE IF EXISTS employees CASCADE;
        DROP TABLE IF EXISTS offices CASCADE;
        DROP TABLE IF EXISTS products CASCADE;
        DROP TABLE IF EXISTS productlines CASCADE;

        CREATE TABLE productlines (
          "productLine" VARCHAR(50) PRIMARY KEY,
          "textDescription" VARCHAR(4000),
          "htmlDescription" TEXT,
          "image" BYTEA
        );

        CREATE TABLE products (
          "productCode" VARCHAR(15) PRIMARY KEY,
          "productName" VARCHAR(70) NOT NULL,
          "productLine" VARCHAR(50) NOT NULL,
          "productScale" VARCHAR(10) NOT NULL,
          "productVendor" VARCHAR(50) NOT NULL,
          "productDescription" TEXT NOT NULL,
          "quantityInStock" INTEGER NOT NULL,
          "buyPrice" NUMERIC(10,2) NOT NULL,
          "MSRP" NUMERIC(10,2) NOT NULL,
          FOREIGN KEY ("productLine") REFERENCES productlines("productLine")
        );

        CREATE TABLE offices (
          "officeCode" VARCHAR(10) PRIMARY KEY,
          "city" VARCHAR(50) NOT NULL,
          "phone" VARCHAR(50) NOT NULL,
          "addressLine1" VARCHAR(50) NOT NULL,
          "addressLine2" VARCHAR(50),
          "state" VARCHAR(50),
          "country" VARCHAR(50) NOT NULL,
          "postalCode" VARCHAR(15) NOT NULL,
          "territory" VARCHAR(10) NOT NULL
        );

        CREATE TABLE employees (
          "employeeNumber" INTEGER PRIMARY KEY,
          "lastName" VARCHAR(50) NOT NULL,
          "firstName" VARCHAR(50) NOT NULL,
          "extension" VARCHAR(10) NOT NULL,
          "email" VARCHAR(100) NOT NULL,
          "officeCode" VARCHAR(10) NOT NULL,
          "reportsTo" INTEGER,
          "jobTitle" VARCHAR(50) NOT NULL,
          FOREIGN KEY ("reportsTo") REFERENCES employees("employeeNumber"),
          FOREIGN KEY ("officeCode") REFERENCES offices("officeCode")
        );

        CREATE TABLE customers (
          "customerNumber" INTEGER PRIMARY KEY,
          "customerName" VARCHAR(50) NOT NULL,
          "contactLastName" VARCHAR(50) NOT NULL,
          "contactFirstName" VARCHAR(50) NOT NULL,
          "phone" VARCHAR(50) NOT NULL,
          "addressLine1" VARCHAR(50) NOT NULL,
          "addressLine2" VARCHAR(50),
          "city" VARCHAR(50) NOT NULL,
          "state" VARCHAR(50),
          "postalCode" VARCHAR(15),
          "country" VARCHAR(50) NOT NULL,
          "salesRepEmployeeNumber" INTEGER,
          "creditLimit" NUMERIC(10,2),
          FOREIGN KEY ("salesRepEmployeeNumber") REFERENCES employees("employeeNumber")
        );

        CREATE TABLE payments (
          "customerNumber" INTEGER,
          "checkNumber" VARCHAR(50),
          "paymentDate" DATE NOT NULL,
          "amount" NUMERIC(10,2) NOT NULL,
          PRIMARY KEY ("customerNumber", "checkNumber"),
          FOREIGN KEY ("customerNumber") REFERENCES customers("customerNumber")
        );

        CREATE TABLE orders (
          "orderNumber" INTEGER PRIMARY KEY,
          "orderDate" DATE NOT NULL,
          "requiredDate" DATE NOT NULL,
          "shippedDate" DATE,
          "status" VARCHAR(15) NOT NULL,
          "comments" TEXT,
          "customerNumber" INTEGER NOT NULL,
          FOREIGN KEY ("customerNumber") REFERENCES customers("customerNumber")
        );

        CREATE TABLE orderdetails (
          "orderNumber" INTEGER,
          "productCode" VARCHAR(15),
          "quantityOrdered" INTEGER NOT NULL,
          "priceEach" NUMERIC(10,2) NOT NULL,
          "orderLineNumber" SMALLINT NOT NULL,
          PRIMARY KEY ("orderNumber", "productCode"),
          FOREIGN KEY ("orderNumber") REFERENCES orders("orderNumber"),
          FOREIGN KEY ("productCode") REFERENCES products("productCode")
        );


        """
        try:
            with self.engine.connect() as connection:
                connection.execute(text(ddl_script))
            logging.info("✅ Database schema build completely finalized inside the instance container.")
        except Exception as e:
            logging.critical(f"❌ Initial schema deployment failed tracking sequence: {e}")

# Self-contained initialization hook for container lifecycle validation execution
if __name__ == "__main__":
    # Local check parameter mapping fallback strategy
    os.environ["DB_HOST"] = "localhost"
    db = DatabaseManager()
    db.initialize_schema()