# JavaScript 错误处理指南

## ReferenceError 问题

### 问题描述
尝试使用未声明的变量时会抛出 `ReferenceError`。

### 常见原因
1. 变量未声明
2. 变量作用域问题
3. 拼写错误

### 解决方案

#### 1. 检查变量声明
```javascript
// 错误
console.log(myVariable); // ReferenceError

// 正确
let myVariable = "Hello";
console.log(myVariable);
```

#### 2. 检查作用域
```javascript
function myFunction() {
    let localVar = "local";
}
console.log(localVar); // ReferenceError - localVar 在函数外部不可访问
```

## TypeError 问题

### 问题描述
尝试对不支持某操作的数据类型执行操作时发生。

### 常见类型
1. 调用非函数对象
2. 访问 null 或 undefined 的属性
3. 类型不匹配的操作

### 解决方案

#### 1. 检查函数调用
```javascript
// 错误
let notAFunction = "Hello";
notAFunction(); // TypeError

// 正确
function myFunction() {
    return "Hello";
}
myFunction();
```

#### 2. 检查 null/undefined
```javascript
// 使用可选链操作符
obj?.property?.method?.();

// 或者传统检查
if (obj && obj.property) {
    obj.property.method();
}
```

## Promise 和异步处理

### 常见问题
1. 未正确处理 Promise
2. 回调地狱
3. 异步操作的错误处理

### 解决方案

#### 1. 使用 async/await
```javascript
// 推荐方式
async function fetchData() {
    try {
        const response = await fetch('/api/data');
        const data = await response.json();
        return data;
    } catch (error) {
        console.error('Error fetching data:', error);
    }
}
```

#### 2. 正确的错误处理
```javascript
// Promise 链
fetch('/api/data')
    .then(response => response.json())
    .then(data => console.log(data))
    .catch(error => console.error('Error:', error));
```