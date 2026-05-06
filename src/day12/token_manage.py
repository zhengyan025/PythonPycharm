# import time
# import json
# class MyTokenManager:
#     def __init__(self, refresh_buffer:int=300):
#         self.refresh_buffer = refresh_buffer  # 提前刷新时间（秒）
#         self.access_token = None
#         self.refresh_token = None
#         self.expires_at = 0
#
#     def is_token_expiring(self) -> bool:
#         if not self.access_token or self.expires_at<=time.time():
#             return True
#         if time.time()+self.refresh_buffer>=self.expires_at:
#             return True
#         return False
#
#     def auto_refresh(self,refresh_func=None) -> bool:
#         if not self.is_token_expiring():
#             return True
#         if not self.refresh_token and refresh_func is None:
#             self.clear_tokens()
#             return False
#         try:
#             if refresh_func is None:
#                 new_access,new_refresh,expires_in=self._default_refresh(self.refresh_token)
#             else:
#                 new_access,new_refresh,expires_in=refresh_func(self.refresh_token)
#             self.access_token=new_access
#             self.refresh_token=new_refresh or self.refresh_token
#             self.expires_at=time.time()+expires_in
#             return True
#         except Exception as e:
#             print(f"刷新Token失败:{e}")
#             self.clear_tokens()
#             return False
#     def clear_tokens(self):
#         self.access_token=None
#         self.refresh_token=None
#         self.expires_at=0
#         self._delete_token_file()
#     def save_to_file(self,file_path):
#         data = {
#             'access_token': self.access_token,
#             'refresh_token': self.refresh_token,
#             'expires_at': self.expires_at
#         }
#         with open(file_path, 'w') as f:
#             json.dump(data, f)
#     def load_from_file(self,file_path):
#         try:
#             with open(file_path,'r') as f:
#                 data=json.load(f)
#             self.access_token=data.get('access_token')
#             self.refresh_token=data.get('refresh_token')
#             self.expires_at=data.get('expires_at')
#             return  True
#         except (FileNotFoundError,json.JSONDecodeError,KeyError):
#             self.clear_tokens()
#             return False
#     def _delete_token_file(self,default_file_path:str='token_cache.json'):
#         try:
#             import os
#             if os.path.exists(default_file_path):
#                 os.remove(default_file_path)
#         except Exception:
#             pass
#     def _default_refresh(self,refresh_token):
#         raise NotImplementedError("请实现_default_refresh方法")
# if __name__ == '__main__':
#     def mock_refresh(refresh_token):
#         # 假设成功获取新 Token，有效期 3600 秒
#         new_access = "new_access_token_xyz"
#         new_refresh = "new_refresh_token_abc"   # 有些服务会更新 refresh_token
#         expires_in = 3600
#         return new_access, new_refresh, expires_in
#
#     mgr = MyTokenManager(refresh_buffer=300)    # 提前 5 分钟刷新
#
#     # 从文件加载（假设已经存在 token_cache.json）
#     mgr.load_from_file('token_cache.json')
#
#     # 自动刷新（如果即将过期）
#     if mgr.auto_refresh(refresh_func=mock_refresh):
#         print("Token 有效，使用 access_token:", mgr.access_token)
#         # 保存更新后的 Token 到文件
#         mgr.save_to_file('token_cache.json')
#     else:
#         print("无法获取有效 Token，请重新授权")










import requests  # 用于发送HTTP请求获取Token
import time  # 用于处理Token过期时间、时间戳
import json  # 用于Token信息的序列化/反序列化（存文件/读文件）
from typing import Optional, Dict, Any  # 类型注解，提升代码可读性和安全性
from dataclasses import dataclass  # 数据类，简化数据对象定义
from enum import Enum  # 枚举类，定义固定类型


class TokenType(Enum):
    """
    Token 类型枚举
    用于区分 Access Token（访问令牌）和 Refresh Token（刷新令牌）
    """
    ACCESS = "access"  # 访问令牌：用于接口鉴权，有效期短
    REFRESH = "refresh"  # 刷新令牌：用于获取新的Access Token，有效期长


@dataclass
class TokenInfo:
    """
    Token 信息数据类
    统一封装所有与Token相关的字段，方便管理和传递
    """
    # 必传字段：访问令牌，实际接口请求使用
    access_token: str
    # 可选字段：刷新令牌，用于过期后重新获取Token
    refresh_token: Optional[str] = None
    # Token类型，默认Bearer（OAuth2标准格式）
    token_type: str = "Bearer"
    # 有效期（秒），默认1小时
    expires_in: int = 3600
    # 权限范围，可选
    scope: Optional[str] = None
    # Token创建时间戳，用于判断是否过期
    created_at: float = 0.0

    def __post_init__(self):
        """
        数据类初始化后自动执行
        如果未手动传入创建时间，则自动设置为当前时间
        """
        if self.created_at == 0.0:
            self.created_at = time.time()

    def is_expired(self, buffer_seconds: int = 300) -> bool:
        """
        检查 Token 是否即将过期 / 已过期
        :param buffer_seconds: 缓冲秒数（提前60秒判定过期，避免请求时刚好失效）
        :return: True=过期，False=有效
        """
        # 当前时间 >= (创建时间 + 有效期 - 缓冲时间) → 判定为过期
        return time.time() >= (self.created_at + self.expires_in - buffer_seconds)

    def to_dict(self) -> Dict[str, Any]:
        """
        将Token对象转换为字典
        用于保存到文件（JSON序列化）
        """
        return {
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "token_type": self.token_type,
            "expires_in": self.expires_in,
            "scope": self.scope,
            "created_at": self.created_at
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TokenInfo':
        """
        从字典数据创建 TokenInfo 对象
        用于从文件读取后反序列化
        :param data: 字典格式的Token数据
        :return: TokenInfo实例
        """
        return cls(
            access_token=data.get('access_token', ''),
            refresh_token=data.get('refresh_token'),
            token_type=data.get('token_type', 'Bearer'),
            expires_in=data.get('expires_in', 3600),
            scope=data.get('scope'),
            created_at=data.get('created_at', time.time())
        )


class TokenManager:
    """
    Token 管理器（核心类）
    功能：自动管理Token获取、过期检查、本地持久化、刷新逻辑
    """

    def __init__(
            self,
            token_url: str,  # 获取Token的接口地址
            client_id: str,  # 客户端ID（OAuth2认证用）
            client_secret: str,  # 客户端密钥
            storage_path: Optional[str] = "token.json",  # Token本地存储文件路径（可选）
            refresh_buffer: int = 300
    ):
        """
        初始化 Token 管理器
        1. 保存认证信息
        2. 如果指定了存储路径，自动加载本地已保存的Token
        """
        self.token_url = token_url
        self.client_id = client_id
        self.client_secret = client_secret
        self.storage_path = storage_path
        # 内存中存储的Token信息（优先从内存读取，速度最快）
        self.refresh_buffer = refresh_buffer
        self._token_info: Optional[TokenInfo] = None

        # 如果设置了本地存储路径，尝试从文件加载Token
        if storage_path:
            self._load_token()

    @property
    def access_token(self) -> Optional[str]:
        """
        属性方法：获取有效的 Access Token
        自动检查：内存有值 + 未过期 → 才返回
        :return: 有效Token 或 None
        """
        if self._token_info and not self._token_info.is_expired(buffer_seconds=self.refresh_buffer):
            return self._token_info.access_token
        return None

    @property
    def refresh_token(self) -> Optional[str]:
        """
        属性方法：获取 Refresh Token
        不检查过期，直接返回内存中存储的值
        """
        if self._token_info:
            return self._token_info.refresh_token
        return None

    def _load_token(self):
        """
        内部方法：从本地文件加载Token
        程序启动时自动调用
        """
        import os
        # 存储路径存在 + 文件存在 → 读取
        if self.storage_path and os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, 'r') as f:
                    data = json.load(f)
                # 把读取的字典转为TokenInfo对象
                self._token_info = TokenInfo.from_dict(data)
            except Exception as e:
                # 加载失败不影响主程序，仅打印提示
                print(f"加载 Token 失败: {e}")

    def _save_token(self):
        """
        内部方法：将Token保存到本地文件
        每次更新Token时自动调用
        """
        if self.storage_path and self._token_info:
            try:
                with open(self.storage_path, 'w') as f:
                    # 转为字典后写入JSON文件
                    json.dump(self._token_info.to_dict(), f)
            except Exception as e:
                print(f"保存 Token 失败: {e}")

    def set_token(self, token_data: Dict[str, Any]):
        """
        外部调用方法：手动设置新的Token信息
        常用于：登录成功、刷新Token成功后
        """
        self._token_info = TokenInfo.from_dict(token_data)
        # 保存到本地文件，实现持久化
        self._save_token()

    def clear_token(self):
        """
        外部调用方法：清除所有Token
        常用于：退出登录
        1. 清空内存Token
        2. 删除本地存储文件
        """
        self._token_info = None
        if self.storage_path:
            import os
            if os.path.exists(self.storage_path):
                os.remove(self.storage_path)


    def _get_new_token(self):
        data = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret
        }
        resp = requests.post(self.token_url, data=data)
        return resp.json()

    def _refresh_token(self):
        return self._get_new_token()

    def get_valid_token(self):
        if self.access_token:
            return self.access_token

        token_data = self._refresh_token()
        self.set_token(token_data)
        return self.access_token


# ====================== 测试 ======================
token_manager = TokenManager(
    token_url="http://127.0.0.1:8000/oauth/token",
    client_id="test_client_id",
    client_secret="test_client_secret"
)

print("✅ 有效Token：", token_manager.get_valid_token())