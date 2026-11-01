"""Frozen .6 receipt regression helper from0dec; never used by active source tools."""

def require(value, message):
    if not value:
        raise ValueError(message)


def false_flags(obj, names):
    require(type(obj) is dict and all(obj.get(name) is False for name in names),
            'required false flags changed: '+', '.join(names))


def completed_naming_windows_receipt(windows):
    """Validate the exact attributed .6 receipt, without claiming a host run here."""
    pin = 'c8881a316448547b57436c8ca2e889a7af652ec4'
    qualified = windows['qualified_final_naming_source']
    require(windows['current_edition'] == '2026.10.31.6'
            and windows['current_edition_Windows_validation'] == 'SCOPED_PASS',
            'Completed Windows receipt belongs only to the named edition')
    expected = {'commit': pin, 'Windows_source_checks': 25, 'editor_checks': 6,
        'naming_checks': 5, 'naming_tests': 19, 'native_files': 391, 'LFS_pointers': 0,
        'completion_receipt_sha256': '8681d5b4fa1fc1971abfa925019cc1091d31293623fdadd427b85865115c0290',
        'source_receipt_sha256': '9551420c2f1e8818afcee3edc40075d783dba01c03ace9456845d2128c631cb9',
        'preflight_sha256': '04dc05f7b66a9ad102e0919fbc7b999e6bd33310b5e93388ad6df94033bd1b97'}
    require(all(type(qualified.get(key)) is type(value) and qualified[key] == value
                for key, value in expected.items()), 'Completed naming Windows receipt identity/count differs')
    require(qualified['native_and_overlay_equal_user_confirmed_c3'] is True,
            'Completed naming payload equivalence missing')
    false_flags(qualified, ['exact_final_folder_GUI_rerun', 'full_Windows_suite_claimed'])
    false_flags(windows, ['native_game_tested'])
    require(windows['desktop_current'] == {'commit': pin, 'branch': 'main',
                'clean_reported': True, 'launcher_pin': pin,
                'root': r'C:\Users\ian_c\Documents\DLVA\Deus-Lo-Vult',
                'completed_UTC': '2026-11-01T01:30:09Z'},
            'Completed desktop/launcher parity receipt differs')
    return True
