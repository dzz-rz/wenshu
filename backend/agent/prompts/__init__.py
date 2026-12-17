from pathlib import Path

import aiofiles


async def read_prompt(prompt_name: str):
    file_path = Path(__file__).parent / f"{prompt_name}.md"
    async with aiofiles.open(file_path, "r", encoding="utf-8") as fp:
        md_content = await fp.read()
        return md_content
