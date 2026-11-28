"""01 篇：一次请求里到底装了什么（c01_window）。

包名以 c 开头是为了能被 import：数字开头的目录名不是合法 Python 标识符。
只做四件事：构造 messages、检查工具成对与相邻、把 messages 渲染成两版伪 token 流、
对渲染结果做规范化指纹。不发请求，不依赖 tokenizer。
"""
