CREATE TABLE events (
 tenant TEXT NOT NULL, job TEXT NOT NULL, attempt INTEGER NOT NULL,
 start INTEGER NOT NULL, end INTEGER NOT NULL, status TEXT NOT NULL, tokens INTEGER NOT NULL,
 PRIMARY KEY (tenant, job, attempt)
);
