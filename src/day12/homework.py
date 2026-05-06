#实现一个简单的 Token 管理类，支持设置、获取、检查过期
# import time
# from typing import Optional
# class TokenManager:
#     def __init__(self):
#         self._token: Optional[str] = None
#         self._expire_at: float = 0  # 过期时间戳（秒）
#
#     def set_token(self, token: str, expires_in: int) -> None:
#         self._token = token
#         self._expire_at = time.time() + expires_in
#
#     def get_token(self) -> Optional[str]:
#
#         if self._token and not self.is_expired():
#             return self._token
#         return None
import functools
#     def is_expired(self) -> bool:
#         return self._token is None or time.time() >= self._expire_at

#     def clear(self) -> None:
#         self._token = None
#         self._expire_at = 0


# manager = TokenManager()
# manager.set_token("test_token", 10)
# print(manager.get_token())
# print(manager.is_expired())
# time.sleep(11)
# print(manager.is_expired())
# print(manager.get_token())
# manager.set_token("new_token", 30)
# print(manager.get_token())






# #编写一个重试装饰器，最多重试 3 次
import time
import requests
from requests.exceptions import ConnectionError,Timeout


def retry(max_rertries=3, delay=1,backoff=2,exceptions=(Exception,)):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            current_delay=delay
            last_exception =None
            for attempt in range(max_rertries+1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_rertries:
                        print(f"重试{attempt+1}/{max_rertries}:{e}")
                        print(f"等待{current_delay:.1f}秒后重试...")
                        time.sleep(current_delay)
                        current_delay *= backoff
            raise last_exception
        return wrapper
    return decorator
@retry(max_rertries=3,delay=1,backoff=2,exceptions=(ConnectionError,Timeout))
def fetch_data(url:str):
    response=requests.get(url,timeout=5)
    response.raise_for_status()
    return response.json()
if __name__=="__main__":
    try:
        data=fetch_data("https://httpbin.org/delay/6")
        print("请求成功：",data.get("url"))
    except Exception as e:
        print("请求失败：",e)






#编写支持异步的重试装饰器
import asyncio
import functools
from typing import Callable,Tuple,Type
def async_retry(
        max_retries:int=3,
        delay:float=1.0,
        backoff:float=2.0,
        exceptions:Tuple[Type[Exception],...]=(Exception,),
        ):
    def decorator(func:Callable):
        @functools.wraps(func)
        async def wrapper(*args,**kwargs):
            last_exception=None
            current_delay=delay
            for attempt in range(max_retries+1):
                try:
                    return await func(*args,**kwargs)
                except exceptions as e:
                    last_exception=e
                    if attempt < max_retries:
                        print(f"[异步重试{attempt+1}/{max_retries}]:{e}")
                        await asyncio.sleep(current_delay)
                        current_delay *= backoff
            raise last_exception
        return wrapper
    return decorator
import aiohttp
@async_retry(max_retries=3,delay=1)
async def async_fetch(url:str):
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            response.raise_for_status()
            return await response.json()
async  def main():
    data=await async_fetch("https://httpbin.org/delay/6")
    print(data.get('url'))












