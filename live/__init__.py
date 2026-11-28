"""录制与真实对照：唯一会联网的目录。

只走 OpenAI 兼容协议，标准库 urllib；key 只从环境变量读，不写进任何文件。
离线套件（check_samples）不 import 这里的任何模块。
"""

from __future__ import annotations
