"""Test phần thuần của ztask_bugs.py cùng thư mục (không gọi mạng). Chạy từ gốc repo:

  python -B .claude/skills/dev-qc-bug/scripts/test_ztask_bugs.py
"""
import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest

TOOL = Path(__file__).with_name('ztask_bugs.py')
spec = importlib.util.spec_from_file_location('ztask_bugs', TOOL)
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def issue(key: str, state: str, sprint: str = 's21') -> dict:
    return {'key': key, 'sprintId': sprint, 'state': {'name': state}}


class RootTest(unittest.TestCase):
    def test_root_is_the_nearest_folder_with_git(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp) / 'repo'
            deep = repo / '.claude' / 'skills' / 'dev-qc-bug' / 'scripts'
            deep.mkdir(parents=True)
            (repo / '.git').mkdir()
            self.assertEqual(tool.find_root(deep), repo)
            self.assertEqual(tool.find_root(repo / '.claude'), repo)

    def test_this_copy_resolves_to_its_repo(self):
        self.assertTrue((tool.ROOT / '.git').exists())
        self.assertTrue(TOOL.is_relative_to(tool.ROOT))


class SourceTest(unittest.TestCase):
    def test_link_and_short_form(self):
        self.assertEqual(tool.parse_source('https://ztask.zingplay.com/projects/BIDA/cycle/21/tasklist'), ('BIDA', 21))
        self.assertEqual(tool.parse_source('https://ztask.zingplay.com/projects/bida/cycle/21/kanban?x=1'), ('BIDA', 21))
        self.assertEqual(tool.parse_source('BIDA/21'), ('BIDA', 21))

    def test_rejects_links_without_cycle(self):
        for text in ['https://ztask.zingplay.com/projects/BIDA/list?peek=BIDA-898', 'BIDA', 'BIDA-898', '21']:
            with self.assertRaises(SystemExit):
                tool.parse_source(text)

    def test_sprint_is_matched_by_sequence_number_only(self):
        sprints = [{'id': 'a', 'sequenceId': 20, 'name': 'build#196'}, {'id': 'b', 'sequenceId': 21, 'name': 'godot_version'}]
        self.assertEqual(tool.pick_sprint(sprints, 21)['id'], 'b')
        with self.assertRaises(SystemExit):
            tool.pick_sprint(sprints, 22)
        with self.assertRaises(SystemExit):
            tool.pick_sprint(sprints + [{'id': 'c', 'sequenceId': 21, 'name': 'trùng'}], 21)

    def test_issue_outside_sprint_stops_the_run(self):
        tool.check_membership([issue('BIDA-883', 'To Do')], 's21')
        with self.assertRaises(SystemExit) as caught:
            tool.check_membership([issue('BIDA-883', 'To Do'), issue('BIDA-865', 'To Do', 's18')], 's21')
        self.assertIn('BIDA-865', str(caught.exception))


class StateTest(unittest.TestCase):
    def test_done_and_close_are_handled_other_states_are_work(self):
        self.assertTrue(tool.is_handled(issue('A-1', 'Done')))
        self.assertTrue(tool.is_handled(issue('A-1', ' close ')))
        for state in ['To Do', 'In Progress', 'Reopen', '']:
            self.assertFalse(tool.is_handled(issue('A-1', state)), state)

    def test_counts_by_state_name(self):
        issues = [issue('A-1', 'To Do'), issue('A-2', 'To Do'), issue('A-3', 'Close')]
        self.assertEqual(tool.state_counts(issues), {'To Do': 2, 'Close': 1})


class LedgerTest(unittest.TestCase):
    LEDGER = '\n'.join([
        '# Bug QC cycle 21', '',
        '| | |', '|---|---|', '| Nguồn | link |', '',
        '## Bảng', '',
        '| Bug | Tóm tắt | Loại | Tiến độ | Commit |',
        '|---|---|---|---|---|',
        '| BIDA-885 | chat | Sửa | Đã đăng 2026-11-18 | abc1234 |',
        '| BIDA-903 | hết vàng | Cần chốt | Chờ user chốt | |',
        '| BIDA-886 | chữ phiên bản | Sửa | Đã sửa, chờ duyệt comment | def5678 |',
    ])

    def test_reads_progress_column_by_header(self):
        self.assertEqual(tool.read_ledger(self.LEDGER), {
            'BIDA-885': 'Đã đăng 2026-11-18', 'BIDA-903': 'Chờ user chốt', 'BIDA-886': 'Đã sửa, chờ duyệt comment'})
        self.assertEqual(tool.read_ledger('không có bảng'), {})

    def test_escaped_pipe_in_a_cell_does_not_shift_columns(self):
        text = '\n'.join(['| Bug | Tóm tắt | Loại | Tiến độ |', '|---|---|---|---|',
                          '| BIDA-902 | thẻ `<color = RED>` hiện nguyên, cột A \\| B | Sửa | Đang sửa |'])
        self.assertEqual(tool.read_ledger(text), {'BIDA-902': 'Đang sửa'})

    def test_note_marks_new_and_reopened(self):
        ledger = tool.read_ledger(self.LEDGER)
        self.assertEqual(tool.ledger_note(issue('BIDA-907', 'To Do'), ledger), 'mới')
        self.assertEqual(tool.ledger_note(issue('BIDA-885', 'To Do'), ledger), 'MỞ LẠI')
        self.assertEqual(tool.ledger_note(issue('BIDA-885', 'Done'), ledger), 'Đã đăng 2026-11-18')
        self.assertEqual(tool.ledger_note(issue('BIDA-903', 'To Do'), ledger), 'Chờ user chốt')

    def test_bug_finished_by_the_other_side_then_reopened_is_marked(self):
        ledger = {'BIDA-891': 'Xong ở server 2026-11-21'}
        self.assertEqual(tool.ledger_note(issue('BIDA-891', 'To Do'), ledger), 'MỞ LẠI')
        self.assertEqual(tool.ledger_note(issue('BIDA-891', 'Done'), ledger), 'Xong ở server 2026-11-21')


class FollowTest(unittest.TestCase):
    def test_waiting_and_handed_off_bugs_are_followed(self):
        for progress in ['Chờ design', 'chờ QC trả lời', 'Đã chuyển server 2026-11-18']:
            self.assertTrue(tool.is_followed(progress), progress)
        for progress in ['Đã đăng 2026-11-18', 'Nháp: Done', 'Chưa xem', 'mới', 'MỞ LẠI']:
            self.assertFalse(tool.is_followed(progress), progress)

    def test_last_comment_is_the_newest_one(self):
        comments = [{'createdAt': '2026-11-18T03:00:00.000Z', 'author': {'displayName': 'Dev'}},
                    {'createdAt': '2026-11-18T09:30:00.000Z', 'author': {'displayName': 'Design'}}]
        note = tool.last_comment_note(comments)
        self.assertTrue(note.startswith('2 comment, mới nhất Design '), note)
        self.assertEqual(tool.last_comment_note([]), '0 comment')

    def test_names_come_from_wrapped_user_rows(self):
        row = {'assignees': [{'userId': 'u1', 'user': {'displayName': 'Anh A'}}, {'user': {'email': 'b@x'}}]}
        self.assertEqual(tool.assignee_names(row), 'Anh A, b@x')
        self.assertEqual(tool.assignee_names({'assignees': []}), '—')
        self.assertEqual(tool.person({'displayName': 'QC'}), 'QC')

    def test_account_is_the_email_local_part(self):
        self.assertEqual(tool.account_of({'email': 'TrangTT@example.com'}), 'trangtt')
        self.assertEqual(tool.account_of({'userId': 'u1', 'user': {'email': 'dev2@example.com'}}), 'dev2')
        self.assertEqual(tool.account_of({'displayName': 'không có email'}), '?')


class ComeBackTest(unittest.TestCase):
    """Bug đã trả lời hoặc đã chuyển cho người khác: khi nào script báo nó quay về phía mình."""
    ME = 'me-id'
    MINE = {'createdAt': '2026-11-20T03:00:00.000Z', 'authorId': 'me-id', 'author': {'displayName': 'Dev'}}
    THEIRS = {'createdAt': '2026-11-20T09:00:00.000Z', 'authorId': 'design-id', 'author': {'displayName': 'Design'}}

    @staticmethod
    def held_by(*emails: str) -> dict:
        return {'key': 'BIDA-903', 'state': {'name': 'To Do'},
                'assignees': [{'user': {'email': email}} for email in emails]}

    def test_reply_is_a_latest_comment_from_someone_else(self):
        row = {'tiến độ': 'Chờ design', 'người nhận': 'minhhn4'}
        issue = self.held_by('minhhn4@example.com')
        self.assertEqual(tool.follow_flags(issue, row, [self.MINE], self.ME), [])
        self.assertEqual(tool.follow_flags(issue, row, [self.MINE, self.THEIRS], self.ME), ['CÓ TRẢ LỜI'])
        self.assertEqual(tool.follow_flags(issue, row, [], self.ME), [])

    def test_bug_no_longer_held_by_the_handed_account_is_flagged_without_any_comment(self):
        row = {'tiến độ': 'Đã chuyển server 2026-11-20', 'người nhận': 'anhbv'}
        self.assertEqual(tool.follow_flags(self.held_by('anhbv@example.com'), row, [self.MINE], self.ME), [])
        self.assertEqual(tool.follow_flags(self.held_by('manhnv2@example.com'), row, [self.MINE], self.ME),
                         ['ĐỔI NGƯỜI NHẬN: anhbv → manhnv2'])
        self.assertEqual(tool.follow_flags(self.held_by(), row, [self.MINE], self.ME), ['ĐỔI NGƯỜI NHẬN: anhbv → —'])

    def test_placeholder_or_empty_holder_in_the_ledger_is_not_compared(self):
        issue = self.held_by('vyhn@example.com')
        for holder in ['', '<tài khoản>', 'người báo bug']:
            self.assertEqual(tool.follow_flags(issue, {'người nhận': holder}, [self.MINE], self.ME), [], holder)

    def test_done_bug_with_a_new_comment_and_finished_handoffs_are_listed(self):
        issues = [{'key': 'BIDA-885', 'state': {'name': 'Done'}}, {'key': 'BIDA-886', 'state': {'name': 'Done'}},
                  {'key': 'BIDA-887', 'state': {'name': 'Close'}}, {'key': 'BIDA-891', 'state': {'name': 'Done'}},
                  {'key': 'BIDA-892', 'state': {'name': 'To Do'}}]
        ledger = {'BIDA-885': {'tiến độ': 'Đã đăng 2026-11-20'}, 'BIDA-886': {'tiến độ': 'Đã đăng 2026-11-20'},
                  'BIDA-887': {'tiến độ': 'Đã đăng 2026-11-20'}, 'BIDA-891': {'tiến độ': 'Đã chuyển server 2026-11-20'},
                  'BIDA-892': {'tiến độ': 'Chờ design'}}
        asked = []

        def comments_of(issue: dict) -> list[dict]:
            asked.append(issue['key'])
            return [self.MINE, self.THEIRS] if issue['key'] == 'BIDA-885' else [self.MINE]

        lines = tool.watch_lines(issues, ledger, comments_of, self.ME)
        self.assertEqual(len(lines), 2, lines)
        self.assertTrue(lines[0].startswith('BIDA-885: đang Done, có comment mới của Design '), lines[0])
        self.assertEqual(lines[1], 'BIDA-891: sổ ghi "Đã chuyển server 2026-11-20", nay đã Done')
        # Bug QC đã Close là kết thúc: không hỏi comment nữa.
        self.assertEqual(asked, ['BIDA-885', 'BIDA-886'])

    def test_ledger_rows_keep_every_column_by_header(self):
        text = '\n'.join(['| Bug | Tính năng | Tóm tắt | Loại | Tiến độ | Commit | Người nhận |', '|---|---|---|---|---|---|---|',
                          '| BIDA-891 | club | quà gia nhập | Server | Đã chuyển server 2026-11-20 | | anhbv |'])
        row = tool.read_ledger_rows(text)['BIDA-891']
        self.assertEqual((row['tính năng'], row['tiến độ'], row['người nhận']), ('club', 'Đã chuyển server 2026-11-20', 'anhbv'))
        self.assertEqual(tool.read_ledger(text), {'BIDA-891': 'Đã chuyển server 2026-11-20'})


class TextTest(unittest.TestCase):
    def test_html_to_text_keeps_lines_and_bullets(self):
        html = '<h2>Mô tả</h2><p>Chữ <code>label_Version</code> lòi ra.</p><ul><li>bước 1</li><li>bước 2</li></ul>'
        self.assertEqual(tool.html_to_text(html), 'Mô tả\nChữ label_Version lòi ra.\n\n- bước 1\n- bước 2')

    def test_body_prefers_plain_text_then_html(self):
        self.assertEqual(tool.body_text({'descriptionText': ' a ', 'descriptionHtml': '<p>b</p>'}), 'a')
        self.assertEqual(tool.body_text({'descriptionText': None, 'bodyHtml': '<p>b</p>'}), 'b')
        self.assertEqual(tool.body_text({}), '')

    def test_safe_name_drops_path_and_forbidden_chars(self):
        self.assertEqual(tool.safe_name('../../godot-đè.png', 'x'), 'godot-đè.png')
        self.assertEqual(tool.safe_name('a<b>:c?.mp4', 'x'), 'abc.mp4')
        self.assertEqual(tool.safe_name('..', 'attachment-1'), 'attachment-1')


class TokenTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_env_wins(self):
        (self.home / '.claude.json').write_text(json.dumps(
            {'mcpServers': {'ztask': {'env': {'ZTASK_PAT': 'ztk_file'}}}}), encoding='utf-8')
        self.assertEqual(tool.find_token({'ZTASK_PAT': ' ztk_env '}, self.home), 'ztk_env')

    def test_claude_user_and_project_scope(self):
        (self.home / '.claude.json').write_text(json.dumps(
            {'projects': {'d:/repo': {'mcpServers': {'ztask': {'env': {'ZTASK_PAT': 'ztk_project'}}}}}}), encoding='utf-8')
        self.assertEqual(tool.find_token({}, self.home), 'ztk_project')

    def test_codex_config(self):
        (self.home / '.codex').mkdir()
        (self.home / '.codex' / 'config.toml').write_text(
            '[mcp_servers.ztask]\ncommand = "uv"\n[mcp_servers.ztask.env]\nZTASK_PAT = "ztk_codex"\n', encoding='utf-8')
        self.assertEqual(tool.find_token({}, self.home), 'ztk_codex')

    def test_missing_token_stops_without_leaking(self):
        with self.assertRaises(SystemExit) as caught:
            tool.find_token({}, self.home)
        self.assertNotIn('ztk_', str(caught.exception))

    def test_plain_http_is_refused(self):
        self.assertEqual(tool.base_url({}), tool.DEFAULT_URL)
        self.assertEqual(tool.base_url({'ZTASK_URL': 'http://localhost:4000/api/v1/'}), 'http://localhost:4000/api/v1')
        with self.assertRaises(SystemExit):
            tool.base_url({'ZTASK_URL': 'http://ztask.zingplay.com/api/v1'})


class ReadOnlyTest(unittest.TestCase):
    def test_script_only_sends_get(self):
        """Ghi lên ZTask chỉ đi qua MCP (có bước xác nhận). Script này không được có đường ghi."""
        source = TOOL.read_text(encoding='utf-8')
        code = source.split('"""', 2)[2]
        self.assertEqual(code.count('urllib.request.Request('), 1)
        request = code[code.index('urllib.request.Request('):].split('\n', 1)[0]
        self.assertNotIn('data=', request)
        self.assertNotIn('method=', request)
        for verb in ('POST', 'PUT', 'PATCH', 'DELETE'):
            self.assertIsNone(re.search(rf"['\"]{verb}['\"]", code), verb)


if __name__ == '__main__':
    unittest.main()
