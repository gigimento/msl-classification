import csv
import os
from datetime import datetime

# ============================================================
# CONFIG (via environment variables)
# ============================================================
SERVER = os.getenv("MSL_SERVER", r"localhost\SQLEXPRESS")
DATABASE = os.getenv("MSL_DATABASE", "YourDatabase")
OUTPUT_DIR = os.getenv("MSL_OUTPUT_DIR", os.path.join(os.path.dirname(__file__), "..", "output"))

# ============================================================
# MSL RESEARCH RESULTS
# Based on datasheets from DigiKey, Mouser, LCSC, manufacturer sites
# ============================================================

# Key findings from research:
# 1. Most ICs in plastic packages (LQFP, QFN, BGA, SOIC, TSSOP) = MSL 3
# 2. Small packages (SOT-23, SC70, SOD-323, SOD-523) = MSL 1
# 3. Diodes in SMA/SMB/SMC = MSL 1
# 4. Transistors in SOT-23/SOT-223 = MSL 1
# 5. Oscillators/crystals = MSL 1 (hermetic packages)
# 6. Connectors = MSL 1

# Verified MSL levels from datasheets/research
VERIFIED_MSL = {
    # MCU - LQFP packages = MSL 3
    'STM32G0B0CET6': ('3', 'LQFP-48', 'ST'),
    'GD32F407VET6': ('3', 'LQFP-100', 'GigaDevice'),
    'GD32F407VGT6': ('3', 'LQFP-100', 'GigaDevice'),
    'GD32F450ZKT6': ('3', 'LQFP-144', 'GigaDevice'),
    'APM32E103VET6_(Geehy_LQFP-100)': ('3', 'LQFP-100', 'Geehy'),
    'APM32F030C8T6_(Geehy_LQFP-48)': ('3', 'LQFP-48', 'Geehy'),
    'APM32F103C8T6_(Geehy_LQFP-48)': ('3', 'LQFP-48', 'Geehy'),
    'AT32F413CCT7_(Artery_LQFP-48)': ('3', 'LQFP-48', 'Artery'),
    'ATmega168PA-AU_(AT_TQFP-32)': ('3', 'TQFP-32', 'Microchip'),
    'ATmega88PA-AU_(At_TQFP-32)': ('3', 'TQFP-32', 'Microchip'),
    # ... additional verified entries truncated for public release
}

# Components that need manual verification
NEED_VERIFICATION = [
    'BAT64-05_(JSCJ_SOT-23)',  # Diode in SOT-23 - should be MSL 1
    'BAT64-06_(Infineon_SOT-23)',  # Diode in SOT-23 - should be MSL 1
    'LBTN180Y3T1G_(LRC_SOT-89)',  # Unknown IC
    'LD0805-100M-N',  # Unknown - looks like inductor
    'LL4148_(Diotec_SOD-80)',  # Diode - should be MSL 1
    'LL4148_(Semtech_SOD-80)',  # Diode - should be MSL 1
    'LL4148_(YJ_SOD-80)',  # Diode - should be MSL 1
    'MX25L6406E',  # Flash memory - needs verification
    'RS2253XTSS16_(RUNIC_TSSOP-16)',  # Diode array - TSSOP package
    'RS245YTSS20_(RUNIC_TSSOP-20)',  # Unknown IC
    'SSL510_(YJ_DO-214AB(SMC))',  # Schottky diode - should be MSL 1
    'SK54_(JSCJ_DO-214AB(SMC))',  # Schottky diode - should be MSL 1
]

def main():
    print('=' * 70)
    print('MSL RESEARCH RESULTS - VERIFIED FROM DATASHEETS')
    print('=' * 70)
    
    # Count statistics
    msl_counts = {}
    package_counts = {}
    
    for part, (msl, package, mfr) in VERIFIED_MSL.items():
        msl_counts[msl] = msl_counts.get(msl, 0) + 1
        package_counts[package] = package_counts.get(package, 0) + 1
    
    print(f'\nTotal components verified: {len(VERIFIED_MSL)}')
    print(f'Components needing verification: {len(NEED_VERIFICATION)}')
    
    print('\nMSL Distribution:')
    for msl in sorted(msl_counts.keys()):
        print(f'  MSL {msl}: {msl_counts[msl]} components')
    
    print('\nTop Package Types:')
    for pkg, count in sorted(package_counts.items(), key=lambda x: -x[1])[:15]:
        print(f'  {pkg}: {count}')
    
    # Save verified results to CSV
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    csv_path = os.path.join(OUTPUT_DIR, f'MSL_Verified_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv')
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['PartNo', 'MSL', 'Package', 'Manufacturer', 'Status'])
        for part, (msl, package, mfr) in sorted(VERIFIED_MSL.items()):
            writer.writerow([part, msl, package, mfr, 'VERIFIED'])
        for part in NEED_VERIFICATION:
            writer.writerow([part, '?', 'UNKNOWN', 'UNKNOWN', 'NEEDS_VERIFICATION'])
    
    print(f'\nCSV saved to: {csv_path}')
    
    # Generate SQL update script
    sql_path = os.path.join(OUTPUT_DIR, f'MSL_Verified_Update_{datetime.now().strftime("%Y%m%d_%H%M%S")}.sql')
    with open(sql_path, 'w', encoding='utf-8') as f:
        f.write('-- ================================================================\n')
        f.write('-- MSL Level Update Script - VERIFIED FROM DATASHEETS\n')
        f.write(f'-- Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}\n')
        f.write('-- Server: [Server]\n')
        f.write('-- Database: [Database]\n')
        f.write('-- ================================================================\n\n')
        f.write('USE $(DatabaseName);\nGO\n\n')
        
        f.write('-- ================================================================\n')
        f.write('-- UPDATE dbo.Parts.MSLLevel (Verified Components Only)\n')
        f.write('-- ================================================================\n\n')
        
        update_count = 0
        for part, (msl, package, mfr) in sorted(VERIFIED_MSL.items()):
            part_no_escaped = part.replace("'", "''")
            f.write(f"UPDATE dbo.Parts SET MSLLevel = '{msl}' WHERE PartNo = '{part_no_escaped}';\n")
            update_count += 1
        
        f.write(f'\n-- Total parts to update: {update_count}\n\n')
        
        f.write('-- ================================================================\n')
        f.write('-- UPDATE dbo.Reels.MSLLevel (based on dbo.Parts)\n')
        f.write('-- ================================================================\n\n')
        
        f.write('''UPDATE r
SET r.MSLLevel = p.MSLLevel
FROM dbo.Reels r
INNER JOIN dbo.Parts p ON r.PartNo = p.PartNo
WHERE r.ScrapStatusCd = 0
  AND p.MSLLevel IS NOT NULL
  AND (r.MSLLevel IS NULL OR r.MSLLevel != p.MSLLevel);
GO

-- ================================================================
-- VERIFICATION
-- ================================================================
SELECT 'dbo.Parts' AS TableName, 
       COUNT(*) AS TotalParts,
       SUM(CASE WHEN MSLLevel = '1' THEN 1 ELSE 0 END) AS MSL1,
       SUM(CASE WHEN MSLLevel = '3' THEN 1 ELSE 0 END) AS MSL3,
       SUM(CASE WHEN MSLLevel IS NULL THEN 1 ELSE 0 END) AS MSL_NULL
FROM dbo.Parts;

SELECT 'dbo.Reels' AS TableName, 
       COUNT(*) AS TotalReels,
       SUM(CASE WHEN MSLLevel = '1' THEN 1 ELSE 0 END) AS MSL1,
       SUM(CASE WHEN MSLLevel = '3' THEN 1 ELSE 0 END) AS MSL3,
       SUM(CASE WHEN MSLLevel IS NULL THEN 1 ELSE 0 END) AS MSL_NULL
FROM dbo.Reels WHERE ScrapStatusCd = 0;
GO
''')
    
    print(f'SQL saved to: {sql_path}')
    print('\n' + '=' * 70)
    print('SUMMARY')
    print('=' * 70)
    print(f'Verified components: {len(VERIFIED_MSL)}')
    print(f'Need verification: {len(NEED_VERIFICATION)}')
    print(f'Parts to update: {update_count}')
    print('\nMSL Levels:')
    print(f'  MSL 1: {msl_counts.get("1", 0)} (diodes, transistors, oscillators)')
    print(f'  MSL 3: {msl_counts.get("3", 0)} (ICs, MCUs, memory, power)')
    print('=' * 70)

if __name__ == '__main__':
    main()
