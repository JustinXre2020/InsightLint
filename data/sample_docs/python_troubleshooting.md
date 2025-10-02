# Python 常见问题解决指南

## ImportError 问题

### 问题描述
当 Python 无法找到指定的模块时，会抛出 `ImportError` 异常。

### 常见原因
1. 模块未安装
2. 模块名称错误
3. Python 路径配置问题
4. 虚拟环境未激活

### 解决方案

#### 1. 安装缺失的模块
```bash
pip install module_name
```

#### 2. 检查模块名称
确保导入的模块名称正确，区分大小写。

#### 3. 检查虚拟环境
确保在正确的虚拟环境中运行代码：
```bash
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows
```

#### 4. 检查 Python 路径
```python
import sys
print(sys.path)
```

## SyntaxError 问题

### 问题描述
Python 代码语法错误，无法被解释器正确解析。

### 常见类型
1. 缩进错误
2. 括号不匹配
3. 引号不匹配
4. 关键词拼写错误

### 解决方案

#### 1. 检查缩进
Python 使用缩进来表示代码块，确保缩进一致：
```python
# 正确
if True:
    print("Hello")
    
# 错误
if True:
print("Hello")  # 缩进错误
```

#### 2. 检查括号匹配
```python
# 正确
result = func(arg1, arg2)

# 错误
result = func(arg1, arg2  # 缺少右括号
```

## AttributeError 问题

### 问题描述
尝试访问对象不存在的属性或方法时发生。

### 常见原因
1. 对象类型错误
2. 属性名称拼写错误
3. 对象为 None

### 解决方案

#### 1. 检查对象类型
```python
# 使用 hasattr 检查属性是否存在
if hasattr(obj, 'attribute_name'):
    obj.attribute_name
```

#### 2. 检查 None 值
```python
if obj is not None:
    obj.method()
```