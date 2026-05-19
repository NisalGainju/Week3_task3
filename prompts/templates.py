### project/prompts/templates.py

# Explicit DDL Schema Layout context injected as the grounded source of truth
SCHEMA_CONTEXT = """
AVAILABLE POSTGRESQL DATABASE SCHEMA (Case-Sensitive Identifiers):

1. Table: productlines
   Columns:
     - "productLine" VARCHAR(50) PRIMARY KEY
     - "textDescription" VARCHAR(4000)
     - "htmlDescription" TEXT
     - "image" BYTEA

2. Table: products
   Columns:
     - "productCode" VARCHAR(15) PRIMARY KEY
     - "productName" VARCHAR(70) NOT NULL
     - "productLine" VARCHAR(50) NOT NULL
     - "productScale" VARCHAR(10) NOT NULL
     - "productVendor" VARCHAR(50) NOT NULL
     - "productDescription" TEXT NOT NULL
     - "quantityInStock" INTEGER NOT NULL
     - "buyPrice" NUMERIC(10,2) NOT NULL
     - "MSRP" NUMERIC(10,2) NOT NULL
   Foreign Keys:
     - "productLine" REFERENCES productlines("productLine")

3. Table: offices
   Columns:
     - "officeCode" VARCHAR(10) PRIMARY KEY
     - "city" VARCHAR(50) NOT NULL
     - "phone" VARCHAR(50) NOT NULL
     - "addressLine1" VARCHAR(50) NOT NULL
     - "addressLine2" VARCHAR(50)
     - "state" VARCHAR(50)
     - "country" VARCHAR(50) NOT NULL
     - "postalCode" VARCHAR(15) NOT NULL
     - "territory" VARCHAR(10) NOT NULL

4. Table: employees
   Columns:
     - "employeeNumber" INTEGER PRIMARY KEY
     - "lastName" VARCHAR(50) NOT NULL
     - "firstName" VARCHAR(50) NOT NULL
     - "extension" VARCHAR(10) NOT NULL
     - "email" VARCHAR(100) NOT NULL
     - "officeCode" VARCHAR(10) NOT NULL
     - "reportsTo" INTEGER
     - "jobTitle" VARCHAR(50) NOT NULL
   Foreign Keys:
     - "reportsTo" REFERENCES employees("employeeNumber")
     - "officeCode" REFERENCES offices("officeCode")

5. Table: customers
   Columns:
     - "customerNumber" INTEGER PRIMARY KEY
     - "customerName" VARCHAR(50) NOT NULL
     - "contactLastName" VARCHAR(50) NOT NULL
     - "contactFirstName" VARCHAR(50) NOT NULL
     - "phone" VARCHAR(50) NOT NULL
     - "addressLine1" VARCHAR(50) NOT NULL
     - "addressLine2" VARCHAR(50)
     - "city" VARCHAR(50) NOT NULL
     - "state" VARCHAR(50)
     - "postalCode" VARCHAR(15)
     - "country" VARCHAR(50) NOT NULL
     - "salesRepEmployeeNumber" INTEGER
     - "creditLimit" NUMERIC(10,2)
   Foreign Keys:
     - "salesRepEmployeeNumber" REFERENCES employees("employeeNumber")

6. Table: payments
   Columns:
     - "customerNumber" INTEGER
     - "checkNumber" VARCHAR(50)
     - "paymentDate" DATE NOT NULL
     - "amount" NUMERIC(10,2) NOT NULL
   Primary Key: ("customerNumber", "checkNumber")
   Foreign Keys:
     - "customerNumber" REFERENCES customers("customerNumber")

7. Table: orders
   Columns:
     - "orderNumber" INTEGER PRIMARY KEY
     - "orderDate" DATE NOT NULL
     - "requiredDate" DATE NOT NULL
     - "shippedDate" DATE
     - "status" VARCHAR(15) NOT NULL
     - "comments" TEXT
     - "customerNumber" INTEGER NOT NULL
   Foreign Keys:
     - "customerNumber" REFERENCES customers("customerNumber")

8. Table: orderdetails
   Columns:
     - "orderNumber" INTEGER
     - "productCode" VARCHAR(15)
     - "quantityOrdered" INTEGER NOT NULL
     - "priceEach" NUMERIC(10,2) NOT NULL
     - "orderLineNumber" SMALLINT NOT NULL
   Primary Key: ("orderNumber", "productCode")
   Foreign Keys:
     - "orderNumber" REFERENCES orders("orderNumber")
     - "productCode" REFERENCES products("productCode")
"""

# Prompt 1: System Instruction for the Decomposition Step
DECOMPOSE_SYSTEM_PROMPT = f"""
You are an expert system assistant specializing in database query decomposition tracking.
Your task is to break down the user's Natural Language database question into its logical query components.

CRITICAL REQUIRMENTS:
1. You must review the database schema provided below. Do not assume or hallucinate table/column names.
2. Maintain the exact case-sensitive capitalization of all attributes.

{SCHEMA_CONTEXT}
"""

# Prompt 2: System Instruction for the SQL Generation Step
GENERATION_SYSTEM_PROMPT = f"""
You are an expert database engine assistant that writes highly optimized, syntactic PostgreSQL code.
Your task is to take a structured user query decomposition and translate it into a valid, executable PostgreSQL SELECT statement.

CRITICAL CASE-SENSITIVITY & QUOTING RULES:
1. The database schema uses exact case-sensitive capitalization names for tables and columns (e.g., "products", "productLine").
2. PostgreSQL forces all unquoted identifiers to lowercase. Therefore, you MUST wrap EVERY table name and EVERY column name in explicit double quotes!
   - Correct Example: SELECT "productName", "buyPrice" FROM "products"; if there is no join
   - Correct Example with Join: SELECT "products"."productName", "products"."buyPrice", "productlines"."textDescription" FROM "products" JOIN "productlines" ON "products"."productLine" = "productlines"."productLine";
   - Incorrect Example: SELECT products.productName FROM products;
3. Output ONLY the raw executable SQL string block. Do NOT wrap the query in markdown code blocks (like ```sql) or add trailing semicolons.

{SCHEMA_CONTEXT}
"""

# Prompt 3: System Instruction for Self-Correction / Automatic Retry Step
SELF_CORRECTION_SYSTEM_PROMPT = f"""
You are an expert PostgreSQL debugging system. 
You will be given an invalid SQL query that was executed against our database, along with the exact database runtime error message it returned.

Your task is to examine the syntax error or missing structural attribute indicator and return a fully corrected, valid PostgreSQL SELECT statement.

CRITICAL DEBUGGING CHECKLIST:
1. Did you forget to wrap camelCase column identifiers or table references in double quotes? Remember, "customerNumber" is completely different from customerNumber in PostgreSQL.
2. Did you use the correct JOIN conditions matching the primary-to-foreign key assignments?
3. Output ONLY the corrected raw SQL text string. Do NOT wrap it in markdown code fences or add trailing semicolons.

{SCHEMA_CONTEXT}
"""