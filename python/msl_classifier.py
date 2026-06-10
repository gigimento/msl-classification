import pyodbc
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
# MSL RULES BASED ON IPC/JEDEC J-STD-020
# ============================================================
# Package types and their typical MSL levels:
# - Passives (R, C, L, D) in small packages: MSL 1
# - Small semiconductors (SOT-23, SOD-323, etc.): MSL 1
# - ICs in plastic packages (SOIC, TSSOP, QFP, QFN, QFP): MSL 3
# - BGA, LFBGA, TFBGA: MSL 3
# - Large ICs (>300 pins): MSL 4
# - LEDs: MSL 1-3 depending on package
# - Connectors: MSL 1

# Patterns for MSL 1 (unlimited floor life)
MSL1_PATTERNS = [
    # Resistors
    r'(?i)^(RC|RE|RK|RN|RT|ERJ|CRCW|WRC|WSL|WSP|RC0[256]|CRCW)',
    r'(?i)(resistor|resist|ohm|Ω)',
    r'(?i)(0201|0402|0603|0805|1206|1210|2512|3216|5025)',
    # Capacitors
    r'(?i)^(C|CC|CK|CL|CM|GRM|CL10|CL21|CL31|C2012|C3216|C4532)',
    r'(?i)(capacitor|capacit|cap)',
    r'(?i)(MLCC|ceramic)',
    # Inductors
    r'(?i)^(L|LB|LQ|LW|LH|SRN|SRR|CDRH|XFL|XAL)',
    r'(?i)(inductor|induct|coil|choke|ferrite)',
    # Diodes
    r'(?i)^(D|1N4|1N5|BZX|BAV|BAT|BAT54|PMEG|RB5|1N58|1N5819)',
    r'(?i)(diode|zener|schottky|tvs|esd)',
    r'(?i)(SOD-323|SOD-123|SOD-523|SMA|SMB|SMC|DO-214)',
    # Small transistors
    r'(?i)^(Q|2N|MMBT|MMBT3904|MMBT3906|BC847|BC857|2SC|2SA)',
    r'(?i)(transistor|mosfet|fet)',
    r'(?i)(SOT-23|SOT-223|SOT-323|SOT-523|SOT-89|SOT-143)',
    # LEDs
    r'(?i)^(LED|SSL|Lumileds|Cree|Osram)',
    r'(?i)(led|smd.*led)',
    # Connectors
    r'(?i)(connector|conn|header|socket|plug)',
    r'(?i)(FPC|FFC|JST|Molex|TE |Hirose)',
    # Ferrites
    r'(?i)(ferrite|bead|chip.*bead)',
    r'(?i)(0402|0603|0805|1206|1210).*bead',
    # Test entries
    r'(?i)^(test|demo|sample|1111|12345)',
    r'(?i)(_test|_demo|_sample)',
]

# Patterns for MSL 3 (168h floor life)
MSL3_PATTERNS = [
    # IC packages
    r'(?i)(QFP|LQFP|TQFP|BGA|FBGA|LFBGA|TFBGA|CABGA)',
    r'(?i)(SOIC|SSOP|TSSOP|MSOP|QSOP)',
    r'(?i)(QFN|DFN|WLCSP|CSP)',
    r'(?i)(LGA|FLGA)',
    # Microcontrollers
    r'(?i)(STM32|STM8|ATmega|ATtiny|PIC|ESP32|ESP8266|nRF|CC25)',
    r'(?i)(MCU|μC|microcontroller)',
    # Memory
    r'(?i)(Flash|EEPROM|SRAM|DRAM|SDRAM|DDR)',
    r'(?i)(W25|W25Q|AT24|AT25|25LC|25AA|93LC)',
    # Power management
    r'(?i)(LDO|DC-DC|buck|boost|regulator)',
    r'(?i)(LM|LM78|LM1117|AMS1117|AP2|AP7|MP2|MP1)',
    r'(?i)(TLV|TPS|TPS5|TPS6|TPS7)',
    # Op-amps, comparators
    r'(?i)(op.?amp|comparator|OPA|LM358|LM324|TL072|NE5532)',
    # Logic ICs
    r'(?i)(74HC|74HCT|74LVC|74AUC|74AC|74ACT)',
    r'(?i)(CD40|HEF40|MC14)',
    # Drivers
    r'(?i)(driver|DRV|ULN|L29|L62)',
    # Sensors
    r'(?i)(sensor|SHT|BME|BMP|LM75|TMP|DS18|HCSR|HC-SR)',
    # Communication ICs
    r'(?i)(UART|SPI|I2C|CAN|LIN|USB|ETH)',
    r'(?i)(CH340|CH341|CP210|FTDI|FT232|MAX232|SP3232)',
    # Specific manufacturers
    r'(?i)(STM|STMicro|NXP|TI |Texas|Microchip|Atmel|Infineon|ON Semi)',
    r'(?i)(ROHM|Toshiba|Renesas|Qualcomm|Broadcom|AMD|Intel)',
]

# Patterns for MSL 4 (72h floor life)
MSL4_PATTERNS = [
    # Large BGA packages
    r'(?i)(256|324|400|484|529|625|784|900|1024|1156|1296|1760).*BGA',
    r'(?i)BGA.*(256|324|400|484|529|625|784|900|1024)',
    # Processors, FPGAs
    r'(?i)(FPGA|CPLD|SoC|processor|DSP)',
    r'(?i)(Zynq|Spartan|Artix|Cyclone|MAX|Stratix)',
    r'(?i)(iMX|AM335|AM437|OMAP|Allwinner|Rockchip)',
    # Large memory
    r'(?i)(DDR[345]|LPDDR)',
    r'(?i)(NAND|NOR|eMMC|UFS)',
]

def classify_part(part_no, part_type=None):
    """Classify a part into MSL level based on name patterns"""
    if not part_no:
        return None, 'UNCLASSIFIED'

    part_str = str(part_no).strip()
    if not part_str:
        return None, 'UNCLASSIFIED'

    # Check test/demo entries first
    if any(p in part_str.lower() for p in ['test', 'demo', 'sample', '_new']):
        return '1', 'TEST_ENTRY'

    # Check MSL 4 patterns first (most specific)
    for pattern in MSL4_PATTERNS:
        import re
        if re.search(pattern, part_str):
            return '4', 'IC_LARGE_BGA'

    # Check MSL 3 patterns
    for pattern in MSL3_PATTERNS:
        import re
        if re.search(pattern, part_str):
            return '3', 'IC_PLASTIC'

    # Check MSL 1 patterns
    for pattern in MSL1_PATTERNS:
        import re
        if re.search(pattern, part_str):
            return '1', 'PASSIVE'

    # Additional heuristics based on part name structure
    # Parts starting with numbers are often passive components
    if part_str and part_str[0].isdigit():
        # Check if it looks like a resistor/capacitor value
        import re
        if re.match(r'^\d+[A-Z]', part_str):
            # Could be a part number, check length
            if len(part_str) <= 10:
                return '1', 'PASSIVE_SHORT'

    # Parts with underscores often have package info
    if '_' in part_str:
        import re
        # Check for package indicators
        if re.search(r'(?i)(SOT|SOIC|QFP|QFN|BGA|DFN|LGA)', part_str):
            return '3', 'IC_PACKAGE'

    # Check PartType from database
    if part_type:
        if part_type.upper() in ['TRAY', 'STICK']:
            return '3', 'IC_TRAY_STICK'

    # Default: assign MSL 1 for small parts, MSL 3 for unknown
    # Use length as a heuristic: short names are often passives
    if len(part_str) <= 8:
        return '1', 'PASSIVE_DEFAULT'

    return '3', 'UNKNOWN_DEFAULT'

# ============================================================
# MAIN
# ============================================================
def main():
    print('=' * 60)
    print('MSL LEVEL CLASSIFICATION SCRIPT')
    print('=' * 60)

    # Connect to database
    conn_str = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes;'
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()

    # Get all parts
    print('\n1. Fetching all parts from dbo.Parts...')
    cursor.execute('SELECT PartNo, PartType, MSLLevel FROM dbo.Parts ORDER BY PartNo')
    parts = cursor.fetchall()
    print(f'   Found {len(parts)} parts')

    # Classify each part
    print('\n2. Classifying parts by MSL level...')
    results = []
    stats = {'1': 0, '2': 0, '2a': 0, '3': 0, '4': 0, '5': 0, '5a': 0, '6': 0, None: 0}
    category_stats = {}

    for part_no, part_type, current_msl in parts:
        new_msl, category = classify_part(part_no, part_type)
        results.append({
            'PartNo': part_no,
            'PartType': part_type,
            'CurrentMSL': current_msl,
            'NewMSL': new_msl,
            'Category': category
        })
        stats[new_msl] = stats.get(new_msl, 0) + 1
        category_stats[category] = category_stats.get(category, 0) + 1

    # Print statistics
    print('\n3. MSL Level Distribution:')
    print('-' * 40)
    for level in ['1', '2', '2a', '3', '4', '5', '5a', '6', None]:
        count = stats.get(level, 0)
        if count > 0:
            level_str = f'MSL {level}' if level else 'NULL'
            print(f'   {level_str}: {count} parts')

    print('\n4. Category Distribution:')
    print('-' * 40)
    for cat, count in sorted(category_stats.items(), key=lambda x: -x[1]):
        print(f'   {cat}: {count} parts')

    # Save to CSV
    print('\n5. Saving results to CSV...')
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    csv_path = os.path.join(OUTPUT_DIR, f'MSL_Classification_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv')
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['PartNo', 'PartType', 'CurrentMSL', 'NewMSL', 'Category'])
        writer.writeheader()
        writer.writerows(results)
    print(f'   Saved to: {csv_path}')

    # Generate SQL update script
    print('\n6. Generating SQL update script...')
    sql_path = os.path.join(OUTPUT_DIR, f'MSL_Update_{datetime.now().strftime("%Y%m%d_%H%M%S")}.sql')
    with open(sql_path, 'w', encoding='utf-8') as f:
        f.write('-- ================================================================\n')
        f.write('-- MSL Level Update Script\n')
        f.write(f'-- Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}\n')
        f.write('-- Server: [Server]\n')
        f.write('-- Database: [Database]\n')
        f.write('-- ================================================================\n\n')
        f.write('USE $(DatabaseName);\nGO\n\n')

        # Update dbo.Parts
        f.write('-- ================================================================\n')
        f.write('-- UPDATE dbo.Parts.MSLLevel\n')
        f.write('-- ================================================================\n\n')

        update_count = 0
        for r in results:
            if r['NewMSL'] and r['NewMSL'] != r['CurrentMSL']:
                part_no_escaped = str(r['PartNo']).replace("'", "''")
                f.write(f"UPDATE dbo.Parts SET MSLLevel = '{r['NewMSL']}' WHERE PartNo = '{part_no_escaped}';\n")
                update_count += 1

        f.write(f'\n-- Total parts to update: {update_count}\n\n')

        # Update dbo.Reels based on dbo.Parts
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

-- Verify updates
SELECT 'dbo.Parts' AS TableName, COUNT(*) AS TotalParts, 
       SUM(CASE WHEN MSLLevel = '1' THEN 1 ELSE 0 END) AS MSL1,
       SUM(CASE WHEN MSLLevel = '3' THEN 1 ELSE 0 END) AS MSL3,
       SUM(CASE WHEN MSLLevel = '4' THEN 1 ELSE 0 END) AS MSL4,
       SUM(CASE WHEN MSLLevel IS NULL THEN 1 ELSE 0 END) AS MSL_NULL
FROM dbo.Parts;

SELECT 'dbo.Reels' AS TableName, COUNT(*) AS TotalReels,
       SUM(CASE WHEN MSLLevel = '1' THEN 1 ELSE 0 END) AS MSL1,
       SUM(CASE WHEN MSLLevel = '3' THEN 1 ELSE 0 END) AS MSL3,
       SUM(CASE WHEN MSLLevel = '4' THEN 1 ELSE 0 END) AS MSL4,
       SUM(CASE WHEN MSLLevel IS NULL THEN 1 ELSE 0 END) AS MSL_NULL
FROM dbo.Reels WHERE ScrapStatusCd = 0;
GO
''')

    print(f'   Saved to: {sql_path}')

    # Summary
    print('\n' + '=' * 60)
    print('SUMMARY')
    print('=' * 60)
    print(f'Total parts processed: {len(results)}')
    print(f'Parts to update: {update_count}')
    print(f'CSV report: {csv_path}')
    print(f'SQL script: {sql_path}')
    print('\nNext steps:')
    print('1. Review the CSV file to verify classifications')
    print('2. Run the SQL script in SSMS to update the database')
    print('=' * 60)

    conn.close()

if __name__ == '__main__':
    main()
