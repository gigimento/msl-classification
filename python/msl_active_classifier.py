import pyodbc
import csv
import os
import re
import json
from datetime import datetime

# ============================================================
# CONFIG (via environment variables)
# ============================================================
SERVER = os.getenv("MSL_SERVER", r"localhost\SQLEXPRESS")
DATABASE = os.getenv("MSL_DATABASE", "YourDatabase")
OUTPUT_DIR = os.getenv("MSL_OUTPUT_DIR", os.path.join(os.path.dirname(__file__), "..", "output"))

# ============================================================
# ACTIVE COMPONENT PATTERNS (real part numbers, not footprints)
# ============================================================
# These patterns identify real component part numbers
REAL_PART_PATTERNS = [
    # Microcontrollers with manufacturer suffix
    r'(?i)(STM32|STM8|ATmega|ATtiny|PIC|ESP32|ESP8266|nRF|GD32|APM32|APM|AT32)',
    # Memory/Flash
    r'(?i)(W25Q|AT24|AT25|25LC|25AA|93LC|MX25|EN25|ZB25|W25|MB85|AS4C)',
    # Power management with manufacturer
    r'(?i)(LM78|LM1117|AMS1117|AP2|AP7|MP2|MP1|TPS5|TPS6|TPS7|MAX1|MAX2)',
    r'(?i)(TLV|TPS|MCP1|NCP1|AOZ|MP1584|MP3910|TNY)',
    # Interface ICs
    r'(?i)(CH340|CH341|CP210|FTDI|FT23|MAX232|SP3232|DP83|ST3485|ST485)',
    # Logic ICs with specific part numbers
    r'(?i)(74HC|74HCT|74LVC|74AUC|74AC|74ACT|CD40|HEF40)',
    # Op-amps
    r'(?i)(LM358|LM324|TL072|NE5532|MCP600|SGM4)',
    # Sensors
    r'(?i)(INA2|BME|BMP|SHT|TMP|DS18|HCSR|APDS|MCP9)',
    # Drivers
    r'(?i)(DRV|ULN|L29|L62|VNLD)',
    # Transistors with specific part numbers
    r'(?i)(2N7002|BC84|BC85|BC81|BC80|BCP5|BCX5|BSS1|BSS8|MMBT)',
    r'(?i)(IRFR|IRFZ|SISS|STD2|DMP4)',
    # Diodes with specific part numbers
    r'(?i)(BAT54|BAT64|BAV70|BAV99|BAS16|BAS716|1N4148|1N5819)',
    r'(?i)(BZM55|BZT52|BZX84|SMAJ|SMBJ|SMCJ|P6SMB)',
    # Optocouplers
    r'(?i)(PC817|H11L1|TLP2|TCLT)',
    # Oscillators with frequency
    r'(?i)(ECS-|FXO|HC49|YST3|NX3215|FC2012)',
    # Specific manufacturers
    r'(?i)(STM|STMicro|NXP|TI |Texas|Microchip|Atmel|Infineon|ON Semi)',
    r'(?i)(ROHM|Toshiba|Renesas|Qualcomm|Broadcom|AMD|Intel)',
    r'(?i)(Winbond|Macronix|Fujitsu|Everspin|Alliance)',
    r'(?i)(MPS|Silergy|Diodes Inc|Alpha.*Omega|Belling|RUNIC)',
    # Parts with specific package suffixes that indicate real parts
    r'(?i)_[A-Z][a-z]+-[0-9]+$',  # e.g., _STM_SOT-23
    r'(?i)_[A-Z][a-z]+-[0-9]+-[0-9]+$',  # e.g., _TI_SOT-23-5
]

# Generic footprint patterns (NOT real parts)
FOOTPRINT_PATTERNS = [
    r'^_',  # starts with underscore
    r'^(SOIC|SSOP|TSSOP|QFP|BGA|SOT|SOP|DFN|QFN|LGA|CSP)[0-9]',
    r'^(SOD|DO-|TO-|SMA|SMB|SMC)[0-9]',
    r'^(FPGA|MQFP|PQFP|PLCC|SOJ)[0-9]',
    r'_S_BGA_',
    r'_S_Rect_',
    r'_S_C[0-9]',
    r'_S_R[0-9]',
    r'_S_Other',
    r'_S_OtherLead',
    r'_S_SOT_',
    r'_S_SOP_',
    r'_S_QFN_',
    r'_S_QFP_',
    r'_S_DFN_',
    r'_S_LGA_',
    r'_S_CSP_',
    r'_S_Shield',
    r'_S_USBJack',
    r'_S_SimCard',
    r'_S_EarJack',
    r'_S_Filter',
    r'_S_Oscillator',
    r'_S_Trimmer',
    r'_S_TR_',
    r'_S_Tantal',
    r'_S_TANTAL',
    r'_S_MELF',
    r'_S_MLF',
    r'_S_CHIP',
    r'_S_PowerTR',
    r'_S_PLCC',
    r'_S_Switch',
    r'_S_Sus',
    r'Array_',
    r'Insert_',
    r'Shild_',
    r'Other_',
    r'Shim_',
    r'Motor_',
    r'Poligon_',
    r'FlipChip_',
    r'^R[0-9]',
    r'^C[0-9]',
    r'^L[0-9]',
    r'^D[0-9]',
    r'^Q[0-9]',
    r'^U[0-9]',
    r'^J[0-9]',
    r'^F[0-9]',
    r'^Y[0-9]',
    r'^X[0-9]',
    r'^K[0-9]',
    r'^W[0-9]',
    r'^T[0-9]',
    r'^B[0-9]',
    r'^H[0-9]',
    r'^M[0-9]',
    r'^P[0-9]',
    r'^S[0-9]',
    r'^V[0-9]',
    r'^Z[0-9]',
    r'^A[0-9]',
    r'^E[0-9]',
    r'^G[0-9]',
    r'^I[0-9]',
    r'^N[0-9]',
    r'^O[0-9]',
]

def is_real_part(part_no):
    """Check if this is a real component part number (not a footprint)"""
    if not part_no:
        return False
    
    part_str = str(part_no).strip()
    if not part_str:
        return False
    
    # Skip test entries
    if part_str.lower() in ['test', 'demo', 'sample']:
        return False
    
    # Skip numerical-only entries (test artifacts)
    if re.match(r'^[0-9]+$', part_str):
        return False
    
    # Skip entries with tab characters
    if '\t' in part_str:
        return False
    
    # Skip entries that match footprint patterns
    for pattern in FOOTPRINT_PATTERNS:
        if re.search(pattern, part_str):
            return False
    
    # Check if it matches real part patterns
    for pattern in REAL_PART_PATTERNS:
        if re.search(pattern, part_str):
            return True
    
    # Additional heuristics
    # Real parts often have manufacturer suffixes in parentheses
    if re.search(r'\([A-Za-z]+_', part_str):
        return True
    
    # Real parts often have specific suffixes
    if re.search(r'-(TR|T|R|G|B|A|C|D|E|F|L|N|P|Q|S|T|U|V|W|X|Y|Z)$', part_str):
        return True
    
    # Real parts often have specific package indicators
    if re.search(r'_(SOT|SOIC|TSSOP|QFP|QFN|BGA|DFN|LGA|SOP|SSOP|SC70|SOD|DO-|TO-)', part_str):
        return True
    
    return False

def get_part_category(part_no):
    """Categorize the component type"""
    if not part_no:
        return 'UNKNOWN'
    
    part_str = str(part_no).upper()
    
    # Microcontrollers
    if re.search(r'(STM32|STM8|ATMEGA|ATTINY|PIC|ESP32|GD32|APM32|AT32|NRF5)', part_str):
        return 'MCU'
    
    # Memory/Flash
    if re.search(r'(W25Q|AT24|AT25|MX25|EN25|ZB25|MB85|AS4C|SII9)', part_str):
        return 'MEMORY'
    
    # Power management
    if re.search(r'(LM78|LM1117|AMS1117|TPS[0-9]|MAX1|MAX2|MP1|MCP1|NCP1|AOZ|TNY|AP73)', part_str):
        return 'POWER'
    
    # Interface/Communication
    if re.search(r'(CH34|CP21|FT23|DP83|ST3485|ST485|TCAN|THVD|SX12)', part_str):
        return 'INTERFACE'
    
    # Logic
    if re.search(r'(74HC|74HCT|74LVC|74AUC|74AC|74ACT|CD40|HEF40)', part_str):
        return 'LOGIC'
    
    # Op-amps
    if re.search(r'(LM358|LM324|TL07|NE5532|MCP600|SGM4|TPV68)', part_str):
        return 'OPAMP'
    
    # Sensors
    if re.search(r'(INA2|BME|BMP|SHT|TMP|DS18|APDS|MCP9|NST1|NST2)', part_str):
        return 'SENSOR'
    
    # Transistors/MOSFETs
    if re.search(r'(2N7002|BC84|BC85|BC81|BC80|BCP5|BCX5|BSS1|BSS8|MMBT|IRFR|SISS|STD2|DMP4|YJL|YJM)', part_str):
        return 'TRANSISTOR'
    
    # Diodes (Schottky, Zener, TVS)
    if re.search(r'(BAT54|BAT64|BAV70|BAV99|BAS16|BAS716|1N4148|1N5819|BZM55|BZT52|BZX84|SMAJ|SMBJ|SMCJ|P6SMB|B1040|MBR0|MBRS|US1|SS1|SS3|SL1|DSS2|NSR0|PMEG|GS1|1SMA)', part_str):
        return 'DIODE'
    
    # Optocouplers
    if re.search(r'(PC817|H11L1|TLP2|TCLT|BPC-817)', part_str):
        return 'OPTO'
    
    # Oscillators
    if re.search(r'(ECS-|FXO|HC49|YST3|NX3215|FC2012|32\.768)', part_str):
        return 'OSCILLATOR'
    
    # Connectors (should be MSL 1)
    if re.search(r'(CONN|HEADER|SOCKET|PLUG|USB|HDMI|Jack)', part_str):
        return 'CONNECTOR'
    
    # LEDs
    if re.search(r'(LED|KPT|KPHD|HQ19|HQ25|HT19|SFH|BL-HUB)', part_str):
        return 'LED'
    
    return 'IC'

# ============================================================
# MSL LOOKUP TABLE (based on IPC/JEDEC J-STD-020)
# ============================================================
# For each component category, typical MSL levels:
MSL_BY_CATEGORY = {
    'MCU': '3',           # Plastic BGA/QFP packages
    'MEMORY': '3',        # SOIC/SOP/BGA packages
    'POWER': '3',         # SOT-23/SOT-223/SOIC packages
    'INTERFACE': '3',     # SOIC/TSSOP/QFN packages
    'LOGIC': '3',         # SOIC/TSSOP/SC70 packages
    'OPAMP': '3',         # SOT-23/SOIC/SC70 packages
    'SENSOR': '3',        # Various IC packages
    'TRANSISTOR': '1',    # SOT-23/SOT-223/SOT-89 packages (small)
    'DIODE': '1',         # SOD/SMA/SMB/SMC packages (small)
    'OPTO': '3',          # SOP-4/SOP-8 packages
    'OSCILLATOR': '3',    # Various packages
    'CONNECTOR': '1',     # Connectors are MSL 1
    'LED': '1',           # SMD LEDs are typically MSL 1
    'IC': '3',            # Default for unknown ICs
    'UNKNOWN': '1',       # Default for unknown
}

# ============================================================
# MAIN
# ============================================================
def main():
    print('=' * 60)
    print('MSL LEVEL CLASSIFICATION - ACTIVE COMPONENTS ONLY')
    print('=' * 60)

    # Connect to database
    conn_str = f'DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes;'
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()

    # Get all parts
    print('\n1. Fetching all parts from dbo.Parts...')
    cursor.execute('SELECT PartNo, PartType, MSLLevel FROM dbo.Parts ORDER BY PartNo')
    all_parts = cursor.fetchall()
    print(f'   Total parts in database: {len(all_parts)}')

    # Filter to real active components
    print('\n2. Filtering to real active components...')
    active_parts = []
    for part_no, part_type, current_msl in all_parts:
        if is_real_part(part_no):
            category = get_part_category(part_no)
            if category not in ['CONNECTOR', 'LED']:  # Skip connectors and LEDs (definitely MSL 1)
                active_parts.append({
                    'PartNo': part_no,
                    'PartType': part_type,
                    'CurrentMSL': current_msl,
                    'Category': category
                })
    
    print(f'   Real active components found: {len(active_parts)}')

    # Assign MSL levels based on category
    print('\n3. Assigning MSL levels...')
    for part in active_parts:
        part['NewMSL'] = MSL_BY_CATEGORY.get(part['Category'], '3')
    
    # Print statistics
    print('\n4. Category Distribution:')
    print('-' * 40)
    cat_stats = {}
    for part in active_parts:
        cat = part['Category']
        cat_stats[cat] = cat_stats.get(cat, 0) + 1
    for cat, count in sorted(cat_stats.items(), key=lambda x: -x[1]):
        msl = MSL_BY_CATEGORY.get(cat, '?')
        print(f'   {cat}: {count} parts (MSL {msl})')

    print('\n5. MSL Distribution:')
    print('-' * 40)
    msl_stats = {}
    for part in active_parts:
        msl = part['NewMSL']
        msl_stats[msl] = msl_stats.get(msl, 0) + 1
    for msl in ['1', '2', '2a', '3', '4', '5', '5a', '6']:
        count = msl_stats.get(msl, 0)
        if count > 0:
            print(f'   MSL {msl}: {count} parts')

    # Save to CSV
    print('\n6. Saving results to CSV...')
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    csv_path = os.path.join(OUTPUT_DIR, f'MSL_Active_Components_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv')
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['PartNo', 'PartType', 'Category', 'CurrentMSL', 'NewMSL'])
        writer.writeheader()
        writer.writerows(active_parts)
    print(f'   Saved to: {csv_path}')

    # Generate SQL update script
    print('\n7. Generating SQL update script...')
    sql_path = os.path.join(OUTPUT_DIR, f'MSL_Update_{datetime.now().strftime("%Y%m%d_%H%M%S")}.sql')
    with open(sql_path, 'w', encoding='utf-8') as f:
        f.write('-- ================================================================\n')
        f.write('-- MSL Level Update Script - Active Components Only\n')
        f.write(f'-- Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}\n')
        f.write('-- Server: [Server]\n')
        f.write('-- Database: [Database]\n')
        f.write('-- ================================================================\n\n')
        f.write('USE $(DatabaseName);\nGO\n\n')

        # Update dbo.Parts
        f.write('-- ================================================================\n')
        f.write('-- UPDATE dbo.Parts.MSLLevel (Active Components Only)\n')
        f.write('-- ================================================================\n\n')

        update_count = 0
        for part in active_parts:
            if part['NewMSL'] != part['CurrentMSL']:
                part_no_escaped = str(part['PartNo']).replace("'", "''")
                f.write(f"UPDATE dbo.Parts SET MSLLevel = '{part['NewMSL']}' WHERE PartNo = '{part_no_escaped}';\n")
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

-- ================================================================
-- VERIFICATION
-- ================================================================

-- Check dbo.Parts MSL distribution
SELECT 'dbo.Parts' AS TableName, 
       COUNT(*) AS TotalParts,
       SUM(CASE WHEN MSLLevel = '1' THEN 1 ELSE 0 END) AS MSL1,
       SUM(CASE WHEN MSLLevel = '3' THEN 1 ELSE 0 END) AS MSL3,
       SUM(CASE WHEN MSLLevel = '4' THEN 1 ELSE 0 END) AS MSL4,
       SUM(CASE WHEN MSLLevel IS NULL THEN 1 ELSE 0 END) AS MSL_NULL
FROM dbo.Parts;

-- Check dbo.Reels MSL distribution
SELECT 'dbo.Reels' AS TableName, 
       COUNT(*) AS TotalReels,
       SUM(CASE WHEN MSLLevel = '1' THEN 1 ELSE 0 END) AS MSL1,
       SUM(CASE WHEN MSLLevel = '3' THEN 1 ELSE 0 END) AS MSL3,
       SUM(CASE WHEN MSLLevel = '4' THEN 1 ELSE 0 END) AS MSL4,
       SUM(CASE WHEN MSLLevel IS NULL THEN 1 ELSE 0 END) AS MSL_NULL
FROM dbo.Reels WHERE ScrapStatusCd = 0;

-- Show updated active components
SELECT PartNo, MSLLevel, PartType 
FROM dbo.Parts 
WHERE PartNo IN (''' + "','".join([str(p['PartNo']).replace("'", "''") for p in active_parts[:20]]) + "')" + """
ORDER BY MSLLevel, PartNo;
GO
""")

    print(f'   Saved to: {sql_path}')

    # Summary
    print('\n' + '=' * 60)
    print('SUMMARY')
    print('=' * 60)
    print(f'Total parts in database: {len(all_parts)}')
    print(f'Active components identified: {len(active_parts)}')
    print(f'Parts to update: {update_count}')
    print(f'CSV report: {csv_path}')
    print(f'SQL script: {sql_path}')
    print('\nNext steps:')
    print('1. Review the CSV file to verify classifications')
    print('2. Run the SQL script in SSMS to update the database')
    print('3. Verify with verification queries at the end of SQL script')
    print('=' * 60)

    conn.close()

if __name__ == '__main__':
    main()
