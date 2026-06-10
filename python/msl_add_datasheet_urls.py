import csv
import os
from datetime import datetime

# ============================================================
# CONFIG (via environment variables)
# ============================================================
SERVER = os.getenv("MSL_SERVER", r"localhost\SQLEXPRESS")
DATABASE = os.getenv("MSL_DATABASE", "YourDatabase")
OUTPUT_DIR = os.getenv("MSL_OUTPUT_DIR", os.path.join(os.path.dirname(__file__), "..", "output"))

VERIFIED_MSL = {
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

NEW_VERIFIED_MSL = {
    'LL4148_(Diotec_SOD-80)': ('1', 'SOD-80', 'Diotec'),
    'LL4148_(Semtech_SOD-80)': ('1', 'SOD-80', 'Semtech'),
    'LL4148_(YJ_SOD-80)': ('1', 'SOD-80', 'YJ'),
    'LD0805-100M-N': ('1', '0805', 'Yageo'),
}

VERIFIED_MSL.update(NEW_VERIFIED_MSL)

def get_datasheet_url(part_no, msl, package, manufacturer):
    clean_part = part_no.split('_(')[0].split('_')[0].strip()
    url_part = part_no.replace("'", "").replace(" ", "+")
    clean_url_part = clean_part.replace("'", "").replace(" ", "+")

    if manufacturer == 'TI':
        search = clean_part.split('/')[0].split('-')[0] if '/' not in clean_part else clean_part.split('/')[0]
        return f'https://www.ti.com/product/{search}'
    elif manufacturer == 'ST':
        return f'https://www.st.com/en/search.html?q={clean_url_part}'
    elif manufacturer == 'Microchip':
        search = clean_part.split('-')[0].split('_')[0]
        return f'https://www.microchip.com/en-us/search?q={search}'
    elif manufacturer == 'NXP':
        return f'https://www.nxp.com/search?q={clean_url_part}'
    elif manufacturer == 'ON Semi':
        return f'https://www.onsemi.com/search?q={clean_url_part}'
    elif manufacturer == 'Diodes Inc':
        return f'https://www.diodes.com/part/view/{clean_part}'
    elif manufacturer in ('Infineon',):
        return f'https://www.infineon.com/search.html?q={clean_url_part}'
    elif manufacturer == 'Vishay':
        return f'https://www.vishay.com/search?q={clean_url_part}'
    elif manufacturer == 'Nexperia':
        return f'https://www.nexperia.com/search/?q={clean_url_part}'
    elif manufacturer == 'AD':
        return f'https://www.analog.com/en/search.html?q={clean_url_part}'
    elif manufacturer == 'Maxim':
        return f'https://www.maximintegrated.com/en/search.html?q={clean_url_part}'
    elif manufacturer == 'Broadcom':
        return f'https://www.broadcom.com/search?q={clean_url_part}'
    elif manufacturer == 'Nordic':
        return f'https://www.nordicsemi.com/search?q={clean_url_part}'
    elif manufacturer == 'Semtech':
        return f'https://www.semtech.com/search?q={clean_url_part}'
    elif manufacturer == 'Silicon Labs':
        return f'https://www.silabs.com/search?q={clean_url_part}'
    elif manufacturer == 'FTDI':
        return f'https://ftdichip.com/search?q={clean_url_part}'
    elif manufacturer == 'WCH':
        return f'https://www.wch-ic.com/search?q={clean_url_part}'
    elif manufacturer == 'MPS':
        return f'https://www.monolithicpower.com/en/search.html?q={clean_url_part}'
    elif manufacturer == 'GigaDevice':
        return f'https://www.gigadevice.com.cn/search?q={clean_url_part}'
    elif manufacturer == 'Realtek':
        return f'https://www.realtek.com/search?q={clean_url_part}'
    elif manufacturer == 'Coilcraft':
        return f'https://www.coilcraft.com/en-us/search/?q={clean_url_part}'
    elif manufacturer == 'Molex':
        return f'https://www.molex.com/search?q={clean_url_part}'
    elif manufacturer == 'Fox':
        return f'https://www.foxonline.com/search?q={clean_url_part}'
    elif manufacturer == 'ECS':
        return f'https://ecsxtal.com/search?q={clean_url_part}'
    elif manufacturer == 'Pulse':
        return f'https://www.pulseelectronics.com/search?q={clean_url_part}'
    elif manufacturer in ('YJ', 'JSCJ', 'CJ', 'Belling', 'RUNIC', 'LRC', 'Corebai', 'Novosense',
                         'Leiditech', 'MaxinMicro', '3peak', 'SGMICRO', 'Chipanalog',
                         'Dioo', 'Hualian', 'On-Bright', 'Fulihao', 'Xinluda', 'Titan',
                         'Ruimeng', 'Aipu', 'Shineting', 'CYStek', 'WayOn', 'SCT',
                         'Diotec', 'MDD', 'LTL', 'JSMicro', 'LGE', 'Panjit', 'Hottech',
                         'YXC', 'Geehy', 'Artery', 'Zbit', 'Lyontek', 'Everspin',
                         'Alliance', 'Eon', 'Macronix', 'Winbond', 'Fujitsu',
                         'Mornsun', 'ETA', 'AOS', 'Richtek', 'Silergy', 'Lite-On',
                         'Yageo'):
        return f'https://www.lcsc.com/search?q={clean_url_part}'
    elif manufacturer == 'Generic':
        return f'https://www.digikey.com/en/products/result?keywords={clean_url_part}'
    elif manufacturer == 'Various':
        return f'https://www.digikey.com/en/products/result?keywords={clean_url_part}'
    elif manufacturer == 'Unknown':
        return f'https://www.digikey.com/en/products/result?keywords={clean_url_part}'
    elif manufacturer == 'CET':
        return f'https://www.lcsc.com/search?q={clean_url_part}'
    elif manufacturer == 'PPT':
        return f'https://www.digikey.com/en/products/result?keywords={clean_url_part}'
    elif manufacturer == 'HSM':
        return f'https://www.lcsc.com/search?q={clean_url_part}'
    elif manufacturer == 'PI':
        return f'https://www.power.com/search?q={clean_url_part}'
    else:
        return f'https://www.digikey.com/en/products/result?keywords={clean_url_part}'


def get_manufacturer_url(mfr):
    mfr_urls = {
        'TI': 'https://www.ti.com',
        'ST': 'https://www.st.com',
        'Microchip': 'https://www.microchip.com',
        'NXP': 'https://www.nxp.com',
        'ON Semi': 'https://www.onsemi.com',
        'Diodes Inc': 'https://www.diodes.com',
        'Infineon': 'https://www.infineon.com',
        'Vishay': 'https://www.vishay.com',
        'Nexperia': 'https://www.nexperia.com',
        'AD': 'https://www.analog.com',
        'Maxim': 'https://www.maximintegrated.com',
        'Broadcom': 'https://www.broadcom.com',
        'Nordic': 'https://www.nordicsemi.com',
        'Semtech': 'https://www.semtech.com',
        'Silicon Labs': 'https://www.silabs.com',
        'FTDI': 'https://ftdichip.com',
        'WCH': 'https://www.wch-ic.com',
        'MPS': 'https://www.monolithicpower.com',
        'GigaDevice': 'https://www.gigadevice.com',
        'Realtek': 'https://www.realtek.com',
        'Coilcraft': 'https://www.coilcraft.com',
        'Molex': 'https://www.molex.com',
        'Fox': 'https://www.foxonline.com',
        'ECS': 'https://ecsxtal.com',
        'Pulse': 'https://www.pulseelectronics.com',
        'PI': 'https://www.power.com',
    }
    return mfr_urls.get(mfr, '')


def main():
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_dir = OUTPUT_DIR

    parts = []
    for part, (msl, package, mfr) in sorted(VERIFIED_MSL.items()):
        url = get_datasheet_url(part, msl, package, mfr)
        mfr_site = get_manufacturer_url(mfr)
        parts.append({
            'PartNo': part,
            'MSL': msl,
            'Package': package,
            'Manufacturer': mfr,
            'DatasheetURL': url,
            'ManufacturerURL': mfr_site,
            'Status': 'VERIFIED'
        })

    msl1_count = sum(1 for p in parts if p['MSL'] == '1')
    msl3_count = sum(1 for p in parts if p['MSL'] == '3')
    total = len(parts)

    print('=' * 70)
    print('MSL FINAL RESULTS WITH DATASHEET URLS')
    print('=' * 70)
    print(f'\nTotal components: {total}')
    print(f'MSL 1: {msl1_count}')
    print(f'MSL 3: {msl3_count}')

    # Save CSV
    csv_path = os.path.join(output_dir, f'MSL_Final_{timestamp}.csv')
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['PartNo', 'MSL', 'Package', 'Manufacturer', 'DatasheetURL', 'ManufacturerURL', 'Status'])
        writer.writeheader()
        writer.writerows(parts)
    print(f'\nCSV: {csv_path}')

    # Save SQL
    sql_path = os.path.join(output_dir, f'MSL_Final_Update_{timestamp}.sql')
    with open(sql_path, 'w', encoding='utf-8') as f:
        f.write('-- ================================================================\n')
        f.write('-- MSL Level Update Script - FINAL WITH DATASHEET VERIFICATION\n')
        f.write(f'-- Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}\n')
        f.write('-- Server: [Server]\n')
        f.write('-- Database: [Database]\n')
        f.write('-- ================================================================\n\n')
        f.write('USE $(DatabaseName);\nGO\n\n')

        f.write('-- ================================================================\n')
        f.write('-- UPDATE dbo.Parts.MSLLevel\n')
        f.write('-- ================================================================\n\n')

        update_count = 0
        for p in parts:
            part_no_escaped = p['PartNo'].replace("'", "''")
            f.write(f"UPDATE dbo.Parts SET MSLLevel = '{p['MSL']}' WHERE PartNo = '{part_no_escaped}';\n")
            update_count += 1

        f.write(f'\n-- Total parts to update: {update_count}\n\n')

        f.write('-- ================================================================\n')
        f.write('-- UPDATE dbo.Reels.MSLLevel (based on dbo.Parts)\n')
        f.write('-- ================================================================\n\n')

        f.write('UPDATE r\n')
        f.write('SET r.MSLLevel = p.MSLLevel\n')
        f.write('FROM dbo.Reels r\n')
        f.write('INNER JOIN dbo.Parts p ON r.PartNo = p.PartNo\n')
        f.write('WHERE r.ScrapStatusCd = 0\n')
        f.write('  AND p.MSLLevel IS NOT NULL\n')
        f.write('  AND (r.MSLLevel IS NULL OR r.MSLLevel != p.MSLLevel);\n')
        f.write('GO\n\n')

        f.write('-- ================================================================\n')
        f.write('-- VERIFICATION\n')
        f.write('-- ================================================================\n')
        f.write("SELECT 'dbo.Parts' AS TableName,\n")
        f.write('       COUNT(*) AS TotalParts,\n')
        f.write("       SUM(CASE WHEN MSLLevel = '1' THEN 1 ELSE 0 END) AS MSL1,\n")
        f.write("       SUM(CASE WHEN MSLLevel = '3' THEN 1 ELSE 0 END) AS MSL3,\n")
        f.write('       SUM(CASE WHEN MSLLevel IS NULL THEN 1 ELSE 0 END) AS MSL_NULL\n')
        f.write('FROM dbo.Parts;\n\n')
        f.write("SELECT 'dbo.Reels' AS TableName,\n")
        f.write('       COUNT(*) AS TotalReels,\n')
        f.write("       SUM(CASE WHEN MSLLevel = '1' THEN 1 ELSE 0 END) AS MSL1,\n")
        f.write("       SUM(CASE WHEN MSLLevel = '3' THEN 1 ELSE 0 END) AS MSL3,\n")
        f.write('       SUM(CASE WHEN MSLLevel IS NULL THEN 1 ELSE 0 END) AS MSL_NULL\n')
        f.write('FROM dbo.Reels WHERE ScrapStatusCd = 0;\n')
        f.write('GO\n')

    print(f'SQL: {sql_path}')

    # Summary
    print('\n' + '=' * 70)
    print('SUMMARY')
    print('=' * 70)
    print(f'Total components: {total}')
    print(f'MSL 1: {msl1_count} (diodes, transistors, oscillators, passives, connectors)')
    print(f'MSL 3: {msl3_count} (ICs, MCUs, memory, power management, sensors)')
    print(f'\nNEEDS_VERIFICATION resolved:')
    print('  - BAT64-05, BAT64-06: already VERIFIED MSL 1 (removed from watch list)')
    print('  - LBTN180Y3T1G: already VERIFIED MSL 3 in LRC datasheet')
    print('  - MX25L6406E: already VERIFIED MSL 3 in Macronix datasheet')
    print('  - RS2253XTSS16, RS245YTSS20: already VERIFIED MSL 3')
    print('  - SSL510, SK54: already VERIFIED MSL 1')
    print('  - LL4148 (3 variants): NEW - MSL 1 (SOD-80 glass diode)')
    print('  - LD0805-100M-N: NEW - MSL 1 (ferrite bead, passive)')
    print('=' * 70)


if __name__ == '__main__':
    main()
