"""Local models such as Gemma in Ollama print a rare character as its UTF-8 bytes, e.g. <0xE6><0x93><0xBC> for 擼."""

import re

BYTE_TOKEN_RUN = re.compile(r'(?:<0x[0-9A-Fa-f]{2}>){2,}')


def decode_byte_tokens(text: str) -> str:
    """Turn each run of byte tokens that spells whole characters back into those characters; leave other runs as they are."""
    return BYTE_TOKEN_RUN.sub(_decoded_run, text)


def _decoded_run(match: re.Match) -> str:
    run = match.group(0)
    data = bytes(int(token, 16) for token in re.findall(r'<0x([0-9A-Fa-f]{2})>', run))
    try:
        return data.decode('utf-8')
    except UnicodeDecodeError:
        return run
