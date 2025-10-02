# API 使用指南

## RESTful API 最佳实践

### HTTP 方法
- `GET`: 获取资源
- `POST`: 创建资源
- `PUT`: 更新整个资源
- `PATCH`: 部分更新资源
- `DELETE`: 删除资源

### 状态码
- `200`: 成功
- `201`: 创建成功
- `400`: 客户端错误
- `404`: 资源不存在
- `500`: 服务器错误

## 认证和授权

### JWT Token
```python
import jwt

# 生成 token
token = jwt.encode({'user_id': 123}, 'secret_key', algorithm='HS256')

# 验证 token
try:
    payload = jwt.decode(token, 'secret_key', algorithms=['HS256'])
except jwt.InvalidTokenError:
    # 处理无效 token
    pass
```

### API Key
```python
import requests

headers = {
    'Authorization': 'Bearer your_api_key_here',
    'Content-Type': 'application/json'
}

response = requests.get('https://api.example.com/data', headers=headers)
```

## 错误处理

### 网络错误
```python
import requests

try:
    response = requests.get('https://api.example.com/data', timeout=10)
    response.raise_for_status()  # 抛出 HTTP 错误
except requests.exceptions.RequestException as e:
    print(f"Request failed: {e}")
```

### 数据验证
```python
def validate_api_response(data):
    required_fields = ['id', 'name', 'email']
    for field in required_fields:
        if field not in data:
            raise ValueError(f"Missing required field: {field}")
    return True
```