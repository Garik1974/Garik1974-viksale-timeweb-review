-- QA74-17 TEST_FIXTURE_ONLY. P47 source provides this contract as a commented instruction.
-- Apply only to the fresh isolated synthetic baseline; this is not a production migration claim.
ALTER TABLE users ADD COLUMN account_type ENUM('private','business') NOT NULL DEFAULT 'private';
