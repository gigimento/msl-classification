/*
=====================================================
MSL + PartType Deployment Script (Template)
=====================================================

INSTRUCTIONS:
1. Replace [DatabaseName] with your database name
2. Verify table names match your schema
3. Run in a transaction

-- Example: Update MSL level for a single part
UPDATE dbo.Parts SET MSLLevel = '3' WHERE PartNo = 'EXAMPLE-PART-001';

-- Sync reels from parts
UPDATE r
SET r.MSLLevel = p.MSLLevel
FROM dbo.Reels r
INNER JOIN dbo.Parts p ON r.PartNo = p.PartNo;

-- Verify
SELECT 'Parts' AS TableName,
       COUNT(*) AS Total,
       SUM(CASE WHEN MSLLevel = '1' THEN 1 ELSE 0 END) AS MSL1,
       SUM(CASE WHEN MSLLevel = '3' THEN 1 ELSE 0 END) AS MSL3,
       SUM(CASE WHEN MSLLevel IS NULL THEN 1 ELSE 0 END) AS MSL_NULL
FROM dbo.Parts;

SELECT 'Reels' AS TableName,
       COUNT(*) AS Total,
       SUM(CASE WHEN MSLLevel = '1' THEN 1 ELSE 0 END) AS MSL1,
       SUM(CASE WHEN MSLLevel = '3' THEN 1 ELSE 0 END) AS MSL3,
       SUM(CASE WHEN MSLLevel IS NULL THEN 1 ELSE 0 END) AS MSL_NULL
FROM dbo.Reels;
*/
