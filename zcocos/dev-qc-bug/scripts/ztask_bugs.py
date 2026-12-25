"""Đọc bug list QC trên ZTask cho skill dev-qc-bug. CHỈ ĐỌC: script chỉ gửi GET, không comment, không đổi trạng thái.

Chạy từ gốc repo, <skill> là thư mục skill đang đọc (.claude/skills/dev-qc-bug hoặc .agents/skills/dev-qc-bug):

  python -B <skill>/scripts/ztask_bugs.py list    <nguồn> [--all]
  python -B <skill>/scripts/ztask_bugs.py fetch   <nguồn> <KEY>... [--frames] [--fps 2]
  python -B <skill>/scripts/ztask_bugs.py members <nguồn>
  python -B <skill>/scripts/ztask_bugs.py frames  <video>... [--fps 2] [--at <giây>...]

<nguồn> là link cycle của ZTask (https://ztask.zingplay.com/projects/BIDA/cycle/20/tasklist) hoặc dạng ngắn BIDA/20.
Số sau "cycle/" là số thứ tự build (sequenceId của sprint), không phải id và không phải số trong tên nhánh. QC log bug
của nhiều build vào cùng một project, nên script chỉ nhận issue có sprintId đúng bằng sprint đó và từ chối KEY nằm
ngoài sprint.

- list: in nguồn đã resolve, số bug theo trạng thái, rồi bảng bug chưa Done/Close (--all: mọi bug). Cột "Sổ" lấy từ
  docs/qc/bugs/cycle-<số>.md nếu có: "mới" là bug chưa có trong sổ, "MỞ LẠI" là bug sổ ghi đã đăng mà QC chuyển về.
  Bug sổ ghi đang chờ người khác ("Chờ ...", "Đã chuyển ...") có thêm số comment, comment mới nhất và dấu "CÓ TRẢ LỜI"
  (comment mới nhất không phải của người chạy) hoặc "ĐỔI NGƯỜI NHẬN" (bug không còn ở tài khoản sổ ghi đã chuyển cho).
  Cuối bảng liệt kê bug đã ra khỏi danh sách việc mà vẫn cần xem: đang Done nhưng có comment mới, hoặc phía nhận đã xong.
- fetch: ghi .tmp/qc/<PROJECT>-cycle-<số>/<KEY>/issue.md (mô tả, comment) và tải file đính kèm vào files/.
  --frames tách thêm khung hình của video thành ảnh lưới (cần ffmpeg trong PATH hoặc `pip install imageio-ffmpeg`).
- members: chủ của token đang dùng, rồi tài khoản, tên trên ZTask và user id của thành viên project, để assign theo
  references/roles.md của skill.
- frames: tách khung hình cho video đã có trên máy. --at xuất khung nguyên cỡ tại các giây chỉ định (ảnh lưới thu nhỏ
  nên chi tiết bé như dải thông báo khó thấy), không dựng lại ảnh lưới.

Token: biến môi trường ZTASK_PAT, không có thì đọc env của MCP "ztask" trong ~/.claude.json hoặc ~/.codex/config.toml.
Token không bao giờ được in ra. ZTASK_URL đổi API gốc (mặc định https://ztask.zingplay.com/api/v1).
"""
import argparse
from datetime import datetime
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tomllib
import urllib.error
import urllib.parse
import urllib.request

def find_root(start: Path) -> Path:
    """Gốc repo: thư mục gần nhất phía trên có .git. Skill nằm ở độ sâu khác nhau (.claude, .agents) nên không đếm cấp."""
    for folder in [start, *start.parents]:
        if (folder / '.git').exists():
            return folder
    return Path.cwd()


ROOT = find_root(Path(__file__).resolve().parent)
DEFAULT_URL = 'https://ztask.zingplay.com/api/v1'
# .tmp/ và docs/ đều bị gitignore ở repo này: file tải về và sổ theo dõi là file local của máy đang chạy.
OUT_DIR = Path('.tmp/qc')
LEDGER_DIR = Path('docs/qc/bugs')
# Done là trạng thái dev chuyển (đã sửa hoặc đã trả lời không sửa), Close là QC xác nhận. Cả hai là "đã xử lý".
HANDLED_STATES = frozenset({'done', 'close'})
# Tiến độ trong sổ bắt đầu bằng chữ này nghĩa là dev đã comment và chuyển Done.
LEDGER_POSTED = 'đã đăng'
# Sổ coi bug là đã xong (mình đã Done, hoặc phía nhận đã xong): trạng thái quay lại chưa Done/Close nghĩa là bị mở lại.
LEDGER_FINISHED = (LEDGER_POSTED, 'xong ở')
# Tiến độ bắt đầu bằng các chữ này nghĩa là bug đang nằm ở người khác (design, server, art, QC): cần xem họ đã trả lời chưa.
LEDGER_FOLLOW = ('chờ', 'đã chuyển')
SOURCE_LINK = re.compile(r'/projects/([A-Za-z0-9_]+)/cycle/(\d+)')
SOURCE_SHORT = re.compile(r'^([A-Za-z0-9_]+)/(\d+)$')
VIDEO_EXT = frozenset({'.mp4', '.mov', '.webm', '.mkv', '.avi'})
PAGE = 200
SHEET_COLS = 3
SHEET_ROWS = 3
FRAME_WIDTH = 640


def parse_source(text: str) -> tuple[str, int]:
    """Link cycle hoặc 'BIDA/21' → (project key viết hoa, số cycle)."""
    match = SOURCE_LINK.search(text) or SOURCE_SHORT.match(text.strip())
    if not match:
        raise SystemExit(f'Không đọc được nguồn "{text}": cần link .../projects/<KEY>/cycle/<số>/... hoặc <KEY>/<số>')
    return match.group(1).upper(), int(match.group(2))


def find_token(env: dict, home: Path) -> str:
    """ZTASK_PAT từ env, rồi env của MCP ztask trong cấu hình Claude/Codex. Không in token ở bất kỳ đâu."""
    token = (env.get('ZTASK_PAT') or '').strip()
    if token:
        return token
    claude = home / '.claude.json'
    if claude.is_file():
        data = json.loads(claude.read_text(encoding='utf-8'))
        scopes = [data] + [p for p in (data.get('projects') or {}).values() if isinstance(p, dict)]
        for scope in scopes:
            token = _mcp_token(scope.get('mcpServers'))
            if token:
                return token
    codex = home / '.codex' / 'config.toml'
    if codex.is_file():
        token = _mcp_token(tomllib.loads(codex.read_text(encoding='utf-8')).get('mcp_servers'))
        if token:
            return token
    raise SystemExit('Thiếu ZTASK_PAT: đặt biến môi trường, hoặc cài MCP "ztask" '
                     '(skill dev-qc-bug, references/ztask.md mục Cài đặt)')


def _mcp_token(servers: object) -> str:
    if not isinstance(servers, dict):
        return ''
    env = (servers.get('ztask') or {}).get('env') or {}
    return str(env.get('ZTASK_PAT') or '').strip()


def base_url(env: dict) -> str:
    url = (env.get('ZTASK_URL') or DEFAULT_URL).rstrip('/')
    host = urllib.parse.urlparse(url).hostname or ''
    if not url.startswith('https://') and host not in ('localhost', '127.0.0.1'):
        raise SystemExit('ZTASK_URL phải là https:// (trừ localhost): không gửi token qua kênh hở')
    return url


class Ztask:
    """Client chỉ đọc: chỉ có GET."""

    def __init__(self, token: str, base: str) -> None:
        self._base = base
        self._headers = {'X-API-Key': token, 'User-Agent': 'bida2d-qc-bugs/1'}

    def _open(self, path: str, query: dict):
        url = self._base + path + ('?' + urllib.parse.urlencode(query) if query else '')
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=self._headers), timeout=60)
        except urllib.error.HTTPError as error:
            body = error.read().decode('utf-8', 'replace')[:300]
            raise SystemExit(f'ZTask trả HTTP {error.code} cho GET {path}: {body}') from None
        except urllib.error.URLError as error:
            raise SystemExit(f'Không nối được ZTask ({path}): {error.reason}') from None

    def get(self, path: str, **query):
        with self._open(path, query) as response:
            return json.load(response)

    def download(self, attachment_id: str, dest: Path) -> int:
        part = dest.with_name(dest.name + '.part')
        size = 0
        with self._open(f'/attachments/{urllib.parse.quote(attachment_id, safe="")}/download', {}) as response:
            with part.open('wb') as out:
                while chunk := response.read(64 * 1024):
                    size += len(chunk)
                    out.write(chunk)
        part.replace(dest)
        return size


def rows(payload: object) -> list[dict]:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ('items', 'data', 'comments'):
            if isinstance(payload.get(key), list):
                return payload[key]
    return []


def pick_sprint(sprints: list[dict], cycle: int) -> dict:
    """Sprint có sequenceId đúng bằng số cycle trong link. Không có hoặc trùng thì dừng, không đoán."""
    found = [s for s in sprints if s.get('sequenceId') == cycle]
    if len(found) != 1:
        known = ', '.join(f'{s.get("sequenceId")}={s.get("name")}' for s in sorted(sprints, key=lambda s: s.get('sequenceId') or 0))
        raise SystemExit(f'Không có đúng một build số {cycle} (thấy {len(found)}). Các build: {known}')
    return found[0]


def check_membership(issues: list[dict], sprint_id: str) -> None:
    stray = [str(i.get('key')) for i in issues if i.get('sprintId') != sprint_id]
    if stray:
        raise SystemExit('Server trả issue ngoài sprint, dừng để không lẫn build: ' + ', '.join(stray))


def is_handled(issue: dict) -> bool:
    return str((issue.get('state') or {}).get('name') or '').strip().lower() in HANDLED_STATES


def state_counts(issues: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for issue in issues:
        name = str((issue.get('state') or {}).get('name') or '?')
        counts[name] = counts.get(name, 0) + 1
    return counts


def read_ledger_rows(text: str) -> dict[str, dict[str, str]]:
    """Bảng của sổ → {KEY: {tên cột viết thường: ô}}. Bảng nhận ra bằng dòng đầu có cột "Bug" và "Tiến độ"."""
    headers: list[str] = []
    result: dict[str, dict[str, str]] = {}
    for line in text.splitlines():
        if not line.lstrip().startswith('|'):
            continue
        # Ô có dấu | phải viết \| ; tách theo | không có \ đứng trước để cột không lệch.
        cells = [c.strip().replace('\\|', '|') for c in re.split(r'(?<!\\)\|', line.strip().strip('|'))]
        if not headers:
            lowered = [c.lower() for c in cells]
            if lowered and lowered[0] == 'bug' and 'tiến độ' in lowered:
                headers = lowered
            continue
        if cells and re.fullmatch(r'[A-Z0-9_]+-\d+', cells[0]):
            result[cells[0]] = dict(zip(headers, cells))
    return result


def read_ledger(text: str) -> dict[str, str]:
    """{KEY: tiến độ} của sổ. Không thấy bảng thì trả rỗng."""
    return {key: row['tiến độ'] for key, row in read_ledger_rows(text).items() if 'tiến độ' in row}


def ledger_note(issue: dict, ledger: dict[str, str]) -> str:
    progress = ledger.get(str(issue.get('key')))
    if progress is None:
        return 'mới'
    if progress.lower().startswith(LEDGER_FINISHED) and not is_handled(issue):
        return 'MỞ LẠI'
    return progress


def latest_comment(comments: list[dict]) -> dict | None:
    return max(comments, key=lambda c: str(c.get('createdAt') or '')) if comments else None


def comment_author_id(comment: dict) -> str:
    return str(comment.get('authorId') or (comment.get('author') or {}).get('id') or '')


def follow_flags(issue: dict, row: dict[str, str], comments: list[dict], my_id: str) -> list[str]:
    """Dấu hiệu một bug đang nằm ở người khác đã quay về phía mình.

    CÓ TRẢ LỜI: comment mới nhất không phải của người chạy (sau khi mình đăng thì comment cuối là của mình).
    ĐỔI NGƯỜI NHẬN: sổ ghi đã chuyển cho một tài khoản mà bug không còn ở tài khoản đó, kể cả khi không ai comment.
    """
    flags = []
    last = latest_comment(comments)
    if last and comment_author_id(last) != my_id:
        flags.append('CÓ TRẢ LỜI')
    handed_to = (row.get('người nhận') or '').strip().lower()
    holders = [account_of(a) for a in issue.get('assignees') or []]
    if re.fullmatch(r'[a-z0-9._-]+', handed_to) and handed_to not in holders:
        flags.append(f'ĐỔI NGƯỜI NHẬN: {handed_to} → {", ".join(holders) or "—"}')
    return flags


def watch_lines(issues: list[dict], ledger_rows: dict[str, dict[str, str]], comments_of, my_id: str) -> list[str]:
    """Bug đã ra khỏi danh sách việc (Done/Close) nhưng vẫn cần xem: QC comment thêm mà chưa mở lại, hoặc phía nhận đã xong."""
    lines = []
    for issue in issues:
        key = str(issue.get('key'))
        progress = (ledger_rows.get(key) or {}).get('tiến độ', '')
        state = str((issue.get('state') or {}).get('name') or '')
        if progress.lower().startswith(LEDGER_POSTED) and state.strip().lower() == 'done':
            last = latest_comment(comments_of(issue))
            if last and comment_author_id(last) != my_id:
                lines.append(f'{key}: đang Done, có comment mới của {person(last.get("author"))} '
                             f'{local_time(last.get("createdAt"))}')
        elif is_followed(progress) and is_handled(issue):
            lines.append(f'{key}: sổ ghi "{progress}", nay đã {state}')
    return lines


class _Text(HTMLParser):
    BLOCK = frozenset({'p', 'div', 'li', 'br', 'h1', 'h2', 'h3', 'h4', 'tr', 'ul', 'ol'})

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.BLOCK:
            self.parts.append('\n')
        if tag == 'li':
            self.parts.append('- ')

    def handle_data(self, data):
        self.parts.append(data)


def html_to_text(html: str) -> str:
    parser = _Text()
    parser.feed(html or '')
    return re.sub(r'\n{3,}', '\n\n', ''.join(parser.parts)).strip()


def body_text(item: dict) -> str:
    for key in ('descriptionText', 'bodyText', 'body', 'content', 'text'):
        if isinstance(item.get(key), str) and item[key].strip():
            return item[key].strip()
    for key in ('descriptionHtml', 'bodyHtml'):
        if isinstance(item.get(key), str) and item[key].strip():
            return html_to_text(item[key])
    return ''


def person(value: object) -> str:
    """Tên hiển thị của một user; nhận cả dòng bọc ngoài có field `user` (assignee, member)."""
    if isinstance(value, dict):
        if isinstance(value.get('user'), dict):
            value = value['user']
        return str(value.get('displayName') or value.get('email') or value.get('id') or '?')
    return '?'


def assignee_names(issue: dict) -> str:
    return ', '.join(person(a) for a in issue.get('assignees') or []) or '—'


def is_followed(progress: str) -> bool:
    return progress.lower().startswith(LEDGER_FOLLOW)


def last_comment_note(comments: list[dict]) -> str:
    if not comments:
        return '0 comment'
    last = max(comments, key=lambda c: str(c.get('createdAt') or ''))
    return f'{len(comments)} comment, mới nhất {person(last.get("author"))} {local_time(last.get("createdAt"))}'


def local_time(iso: object) -> str:
    try:
        return datetime.fromisoformat(str(iso).replace('Z', '+00:00')).astimezone().strftime('%Y-%m-%d %H:%M')
    except ValueError:
        return str(iso or '')


def safe_name(raw: str, fallback: str) -> str:
    name = (raw or '').replace('\\', '/').split('/')[-1]
    name = ''.join(c for c in name if c.isprintable() and c not in '<>:"|?*').strip(' .')
    return name or fallback


def resolve(client: Ztask, source: str) -> tuple[dict, dict, list[dict]]:
    key, cycle = parse_source(source)
    project = client.get(f'/projects/by-key/{key}')
    sprint = pick_sprint(rows(client.get(f'/projects/{project["id"]}/sprints')), cycle)
    issues: list[dict] = []
    while True:
        page = client.get(f'/projects/{project["id"]}/issues', sprintId=sprint['id'], limit=PAGE, offset=len(issues))
        batch = rows(page)
        issues += batch
        total = page.get('total') if isinstance(page, dict) else None
        if not batch or total is None or len(issues) >= total:
            break
    check_membership(issues, sprint['id'])
    issues.sort(key=lambda i: i.get('sequenceId') or 0)
    return project, sprint, issues


def source_line(project: dict, sprint: dict) -> str:
    return (f'NGUỒN project {project.get("identifier")} ({project.get("name")}) {project.get("id")} | '
            f'cycle {sprint.get("sequenceId")} = sprint "{sprint.get("name")}" {sprint.get("id")}')


def work_dir(project: dict, sprint: dict) -> Path:
    return ROOT / OUT_DIR / f'{project.get("identifier")}-cycle-{sprint.get("sequenceId")}'


def cmd_list(client: Ztask, args: argparse.Namespace) -> int:
    project, sprint, issues = resolve(client, args.source)
    ledger_file = ROOT / LEDGER_DIR / f'cycle-{sprint.get("sequenceId")}.md'
    ledger_rows = read_ledger_rows(ledger_file.read_text(encoding='utf-8')) if ledger_file.is_file() else {}
    ledger = {key: row['tiến độ'] for key, row in ledger_rows.items() if 'tiến độ' in row}
    me = client.get('/me')
    my_id = str(me.get('userId') or me.get('id') or '')

    def comments_of(issue: dict) -> list[dict]:
        return rows(client.get(f'/issues/{issue.get("id")}/comments'))

    print(source_line(project, sprint))
    print(f'NGƯỜI CHẠY {person(me)} ({account_of(me)})')
    counts = state_counts(issues)
    print(f'TỔNG {len(issues)} | ' + ' | '.join(f'{name} {n}' for name, n in sorted(counts.items())))
    print(f'SỔ {ledger_file.relative_to(ROOT).as_posix()}: ' + (f'{len(ledger)} bug' if ledger else 'chưa có'))
    shown = issues if args.all else [i for i in issues if not is_handled(i)]
    print(f'\n{"mọi bug" if args.all else "bug chưa Done/Close"}: {len(shown)}')
    # Một cycle chứa cả task công việc của dev lẫn bug QC báo: cột Loại và Người báo để tách hai thứ đó.
    print('KEY | Loại | Trạng thái | Ưu tiên | Người báo | Người nhận | Sửa lúc | Sổ | uuid | Tiêu đề')
    for issue in shown:
        note = ledger_note(issue, ledger)
        if is_followed(note):
            comments = comments_of(issue)
            flags = follow_flags(issue, ledger_rows.get(str(issue.get('key')), {}), comments, my_id)
            note += ''.join(f' — {flag}' for flag in flags) + f' ({last_comment_note(comments)})'
        print(' | '.join([str(issue.get('key')), str((issue.get('issueType') or {}).get('name')),
                          str((issue.get('state') or {}).get('name')), str(issue.get('priority')),
                          account_of(issue.get('reporter')), assignee_names(issue), local_time(issue.get('updatedAt')),
                          note, str(issue.get('id')), str(issue.get('title') or '').replace('\n', ' ')]))
    watch = watch_lines(issues, ledger_rows, comments_of, my_id)
    if watch:
        print('\nĐÃ RA KHỎI DANH SÁCH VIỆC NHƯNG CẦN XEM LẠI:\n' + '\n'.join(f'  {line}' for line in watch))
    # Bug sổ ghi là đang làm nhưng không còn trong sprint: QC đã chuyển build hoặc xoá, cần người xem.
    gone = sorted(set(ledger) - {str(i.get('key')) for i in issues})
    if gone:
        print('\nCÓ TRONG SỔ NHƯNG KHÔNG CÒN TRONG SPRINT: ' + ', '.join(gone))
    return 0


def account_of(value: object) -> str:
    """Tên tài khoản (phần trước @ của email), là cách mọi người gọi nhau; nhận cả dòng bọc ngoài có field `user`."""
    if isinstance(value, dict):
        if isinstance(value.get('user'), dict):
            value = value['user']
        return str(value.get('email') or '').split('@')[0].lower() or '?'
    return '?'


def cmd_members(client: Ztask, args: argparse.Namespace) -> int:
    key, _cycle = parse_source(args.source)
    project = client.get(f'/projects/by-key/{key}')
    me = client.get('/me')
    # Comment và assign đăng dưới tên chủ token, nên in ra để người chạy biết mình đang ghi với danh nghĩa ai.
    print(f'TOKEN ĐANG DÙNG CỦA {person(me)} ({account_of(me)}), quyền {me.get("scope")}')
    print(f'THÀNH VIÊN project {project.get("identifier")} ({project.get("name")})')
    print('Tài khoản | Tên trên ZTask | user id | quyền trong project')
    for member in sorted(rows(client.get(f'/projects/{project["id"]}/members')), key=account_of):
        print(f'{account_of(member)} | {person(member)} | '
              f'{member.get("userId") or (member.get("user") or {}).get("id")} | {member.get("role")}')
    return 0


def cmd_fetch(client: Ztask, args: argparse.Namespace) -> int:
    project, sprint, issues = resolve(client, args.source)
    by_key = {str(i.get('key')).upper(): i for i in issues}
    missing = [k for k in args.keys if k.upper() not in by_key]
    if missing:
        raise SystemExit(f'Không thuộc cycle {sprint.get("sequenceId")} ({sprint.get("name")}): ' + ', '.join(missing))
    print(source_line(project, sprint))
    for key in args.keys:
        issue = by_key[key.upper()]
        folder = work_dir(project, sprint) / str(issue.get('key'))
        (folder / 'files').mkdir(parents=True, exist_ok=True)
        lines = [f'# {issue.get("key")}: {issue.get("title")}', '',
                 f'- uuid: {issue.get("id")}',
                 f'- Trạng thái: {(issue.get("state") or {}).get("name")} | Ưu tiên: {issue.get("priority")} | '
                 f'Loại: {(issue.get("issueType") or {}).get("name")}',
                 f'- Người báo: {person(issue.get("reporter"))} | Người nhận: {assignee_names(issue)} | '
                 f'Tạo: {local_time(issue.get("createdAt"))} | '
                 f'Sửa: {local_time(issue.get("updatedAt"))}',
                 f'- Link: {issue.get("openUrl")}',
                 f'- Build: cycle {sprint.get("sequenceId")} "{sprint.get("name")}"', '',
                 '## Mô tả', '', body_text(issue) or '(không có mô tả)', '']
        files = _pull_files(client, 'issue', str(issue.get('id')), folder / 'files')
        lines += [f'## File đính kèm ({len(files)})', ''] + [f'- {f}' for f in files] + ['']
        comments = rows(client.get(f'/issues/{issue.get("id")}/comments'))
        lines += [f'## Comment ({len(comments)})', '']
        for comment in comments:
            who = person(comment.get('author') or comment.get('user') or comment.get('createdBy'))
            lines += [f'### {who} lúc {local_time(comment.get("createdAt"))}', '', body_text(comment) or '(trống)', '']
            lines += [f'- {f}' for f in _pull_files(client, 'issue_comment', str(comment.get('id')), folder / 'files')]
        (folder / 'issue.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        print(f'\n{issue.get("key")} → {(folder / "issue.md").relative_to(ROOT).as_posix()} '
              f'({len(files)} file, {len(comments)} comment)')
        for name in files:
            print(f'  {name}')
        if args.frames:
            for video in sorted(p for p in (folder / 'files').iterdir() if p.suffix.lower() in VIDEO_EXT):
                for sheet in video_sheets(video, args.fps):
                    print(f'  khung hình: {sheet.relative_to(ROOT).as_posix()}')
    return 0


def _pull_files(client: Ztask, owner_type: str, owner_id: str, folder: Path) -> list[str]:
    result = []
    for item in rows(client.get(f'/attachments/{owner_type}/{owner_id}')):
        name = safe_name(str(item.get('fileName') or ''), f'attachment-{item.get("id")}')
        dest = folder / name
        if not (dest.is_file() and dest.stat().st_size == item.get('size')):
            client.download(str(item.get('id')), dest)
        result.append(f'files/{name} ({item.get("mime")}, {dest.stat().st_size} byte)')
    return result


def find_ffmpeg() -> str:
    found = shutil.which('ffmpeg')
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit('Thiếu ffmpeg: cài ffmpeg vào PATH hoặc `python -m pip install imageio-ffmpeg`') from None


def video_sheets(video: Path, fps: float) -> list[Path]:
    """Tách khung hình theo fps rồi ghép thành ảnh lưới có ghi giây, để xem cả video bằng vài ảnh."""
    out = video.parent / 'frames' / video.stem
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    run = subprocess.run([find_ffmpeg(), '-loglevel', 'error', '-i', str(video), '-vf', f'fps={fps},scale={FRAME_WIDTH}:-2',
                          str(out / 'f_%04d.png')], capture_output=True, text=True, encoding='utf-8', errors='replace')
    frames = sorted(out.glob('f_*.png'))
    if run.returncode != 0 or not frames:
        raise SystemExit(f'ffmpeg không tách được {video.name}: {run.stderr.strip()[:300]}')
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print('  (thiếu Pillow nên không ghép lưới: `python -m pip install Pillow`)')
        return frames
    try:
        font = ImageFont.load_default(size=28)
    except TypeError:
        font = ImageFont.load_default()
    sheets = []
    per_sheet = SHEET_COLS * SHEET_ROWS
    for start in range(0, len(frames), per_sheet):
        tiles = [Image.open(f).convert('RGB') for f in frames[start:start + per_sheet]]
        width, height = tiles[0].size
        sheet = Image.new('RGB', (width * SHEET_COLS, height * -(-len(tiles) // SHEET_COLS)), 'black')
        draw = ImageDraw.Draw(sheet)
        for index, tile in enumerate(tiles):
            x, y = (index % SHEET_COLS) * width, (index // SHEET_COLS) * height
            sheet.paste(tile, (x, y))
            label = f'{(start + index) / fps:.1f}s'
            box = draw.textbbox((x + 6, y + 4), label, font=font)
            draw.rectangle((box[0] - 4, box[1] - 2, box[2] + 4, box[3] + 2), fill='black')
            draw.text((x + 6, y + 4), label, fill='yellow', font=font)
        path = out / f'sheet_{start // per_sheet + 1:02d}.jpg'
        sheet.save(path, quality=82)
        sheets.append(path)
    for frame in frames:
        frame.unlink()
    return sheets


def video_frame_at(video: Path, second: float) -> Path:
    """Một khung nguyên cỡ tại giây chỉ định, để phóng to chi tiết mà ảnh lưới làm mất."""
    out = video.parent / 'frames' / video.stem
    out.mkdir(parents=True, exist_ok=True)
    path = out / f'at_{second:07.2f}s.png'
    run = subprocess.run([find_ffmpeg(), '-loglevel', 'error', '-y', '-ss', f'{second}', '-i', str(video),
                          '-frames:v', '1', str(path)], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if run.returncode != 0 or not path.is_file():
        raise SystemExit(f'ffmpeg không lấy được khung {second}s của {video.name}: {run.stderr.strip()[:300]}')
    return path


def cmd_frames(args: argparse.Namespace) -> int:
    for name in args.videos:
        video = Path(name).resolve()
        if not video.is_file():
            raise SystemExit(f'Không thấy video: {name}')
        made = [video_frame_at(video, t) for t in args.at] if args.at else video_sheets(video, args.fps)
        for path in made:
            print(path.as_posix())
    return 0


def main(argv: list[str]) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description='Đọc bug list QC trên ZTask (chỉ đọc).')
    sub = parser.add_subparsers(dest='command', required=True)
    p_list = sub.add_parser('list', help='bảng bug của một cycle')
    p_list.add_argument('source')
    p_list.add_argument('--all', action='store_true', help='kể cả bug đã Done/Close')
    p_fetch = sub.add_parser('fetch', help='tải mô tả, comment, file đính kèm của từng bug')
    p_fetch.add_argument('source')
    p_fetch.add_argument('keys', nargs='+', metavar='KEY')
    p_fetch.add_argument('--frames', action='store_true', help='tách khung hình video đính kèm')
    p_fetch.add_argument('--fps', type=float, default=2.0)
    p_members = sub.add_parser('members', help='tên và user id của thành viên project')
    p_members.add_argument('source')
    p_frames = sub.add_parser('frames', help='tách khung hình video có sẵn')
    p_frames.add_argument('videos', nargs='+')
    p_frames.add_argument('--fps', type=float, default=2.0)
    p_frames.add_argument('--at', type=float, nargs='+', metavar='GIÂY', help='xuất khung nguyên cỡ tại các giây này')
    args = parser.parse_args(argv)
    if args.command == 'frames':
        return cmd_frames(args)
    client = Ztask(find_token(dict(os.environ), Path.home()), base_url(dict(os.environ)))
    return {'list': cmd_list, 'fetch': cmd_fetch, 'members': cmd_members}[args.command](client, args)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
