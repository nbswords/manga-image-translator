from asyncio import Event, Lock
from typing import Dict, List, Optional

from PIL import Image
from pydantic import BaseModel

from manga_translator import Config
from server.sent_data_internal import fetch_data_stream, NotifyType, fetch_data, post_attributes

class ExecutorInstance(BaseModel):
    ip: str
    port: int
    busy: bool = False
    nonce: Optional[str] = None
    gallery_key: Optional[str] = None
    """The gallery whose earlier pages the executor remembers as translation context."""

    def free_executor(self):
        self.busy = False

    def auth_headers(self) -> Dict[str, str]:
        # The executor rejects internal calls whose X-Nonce differs from the nonce it was started with.
        return {"X-Nonce": self.nonce} if self.nonce else {}

    def url(self, path: str) -> str:
        return "http://"+self.ip+":"+str(self.port)+path

    async def use_gallery(self, gallery_key: Optional[str]) -> None:
        """Clears the executor's page memory when a page comes from another gallery. Unknown galleries keep it."""
        if gallery_key is None or gallery_key == self.gallery_key:
            return
        await self.clear_page_context()
        self.gallery_key = gallery_key

    async def forget_gallery(self) -> None:
        """Clears the page memory and the gallery, so the next page starts fresh whatever gallery it is from."""
        await self.clear_page_context()
        self.gallery_key = None

    async def clear_page_context(self) -> None:
        await post_attributes(self.url("/simple_execute/clear_page_context"), {}, headers=self.auth_headers())

    async def sent(self, image: Image, config: Config):
        return await fetch_data(self.url("/simple_execute/translate"), image, config, headers=self.auth_headers())

    async def sent_stream(self, image: Image, config: Config, sender: NotifyType):
        await fetch_data_stream(self.url("/execute/translate"), image, config, sender, headers=self.auth_headers())

    async def sent_batch(self, images: List[Image.Image], config: Config, batch_size: int):
        """发送批量翻译请求"""
        return await fetch_data(self.url("/simple_execute/translate_batch"),
                               {"images": images, "config": config, "batch_size": batch_size},
                               headers=self.auth_headers())

    async def sent_batch_stream(self, images: List[Image.Image], config: Config, batch_size: int, sender: NotifyType):
        """发送批量翻译流式请求"""
        await fetch_data_stream(self.url("/execute/translate_batch"),
                               {"images": images, "config": config, "batch_size": batch_size}, config, sender,
                               headers=self.auth_headers())

class Executors:
    def __init__(self):
        self.list: List[ExecutorInstance] = []
        self.lock: Lock = Lock()
        self.event = Event()

    def register(self, instance: ExecutorInstance):
        self.list.append(instance)

    def free_executors(self) -> int:
        return len([item for item in self.list if not item.busy])

    async def _find_instance(self):
        while True:
            instance = next((x for x in self.list if x.busy == False), None)
            if instance is not None:
                return instance
            #todo: cricial error: warn should never happen
            await self.event.wait()

    async def find_executor(self) -> ExecutorInstance:
        async with self.lock:  # Using async with for lock management
            instance = await self._find_instance()
            instance.busy = True
            return instance

    async def free_executor(self, instance: ExecutorInstance):
        from server.myqueue import task_queue
        instance.free_executor()
        self.event.set()
        self.event.clear()
        await task_queue.update_event()

executor_instances: Executors = Executors()
