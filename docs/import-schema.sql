-- Local relational staging contract for one isolated synthetic workspace.
-- Never load evaluation answers into the application database.
PRAGMA foreign_keys=ON;
CREATE TABLE customers(customer_id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE);
CREATE TABLE conversations(thread_id TEXT PRIMARY KEY,customer_id TEXT NOT NULL REFERENCES customers,
 UNIQUE(thread_id,customer_id));
CREATE TABLE inbox(email_id TEXT PRIMARY KEY,thread_id TEXT NOT NULL,customer_id TEXT NOT NULL,
 subject TEXT NOT NULL, body TEXT NOT NULL,received TEXT NOT NULL,status TEXT NOT NULL,
 FOREIGN KEY(thread_id,customer_id) REFERENCES conversations(thread_id,customer_id));
CREATE TABLE context_messages(message_id TEXT PRIMARY KEY,thread_id TEXT NOT NULL REFERENCES conversations,
 at TEXT NOT NULL,sender TEXT NOT NULL CHECK(sender IN ('customer','business')),body TEXT NOT NULL);
CREATE INDEX inbox_time ON inbox(received);
CREATE TABLE document_versions(document_id TEXT,version INTEGER CHECK(version>0),section TEXT NOT NULL,
 title TEXT NOT NULL,body TEXT NOT NULL,state TEXT NOT NULL,effective TEXT,author TEXT NOT NULL,
 PRIMARY KEY(document_id,version),CHECK(state='Draft' OR (state='Approved' AND effective IS NOT NULL)));
