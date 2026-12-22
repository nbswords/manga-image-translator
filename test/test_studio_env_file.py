"""Manga Studio creates .env from the shared settings template."""

from MangaStudio_Data.app.core.env_file import create_env_file_if_missing

TEMPLATE = "# keys, \u5bc6\u94a5\r\nGROQ_API_KEY = ''\n".encode('utf-8')


def project_with_template(tmp_path):
    (tmp_path / 'examples').mkdir()
    (tmp_path / 'examples' / 'Example.env').write_bytes(TEMPLATE)
    return tmp_path


def test_new_env_file_is_an_exact_copy_of_the_template(tmp_path):
    root = project_with_template(tmp_path)
    create_env_file_if_missing(str(root))
    assert (root / '.env').read_bytes() == TEMPLATE


def test_an_existing_env_file_is_never_overwritten(tmp_path):
    root = project_with_template(tmp_path)
    (root / '.env').write_bytes(b'GROQ_API_KEY=mine')
    create_env_file_if_missing(str(root))
    assert (root / '.env').read_bytes() == b'GROQ_API_KEY=mine'
