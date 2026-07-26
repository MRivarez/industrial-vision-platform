# 部署说明

## 适用环境

- Windows 10/11 64 位；建议 NVIDIA GPU、已安装与 PyTorch CUDA 12.1 兼容的显卡驱动。
- Python 3.11、Node.js 20 LTS、Git。
- 首次部署需要访问 PyPI、PyTorch 和 npm 软件源。

## 一键部署

1. 解压发布包，或克隆仓库。
2. 用 PowerShell 在项目根目录执行：

   ```powershell
   .\deploy\Deploy-Platform.ps1
   ```

3. 双击 `deploy\Start-Platform.bat`。
4. 浏览器打开 `http://127.0.0.1:3000/workspace`。后端 API 默认使用 `127.0.0.1:9001`；开发代理与一键启动脚本使用同一端口。

首次执行会创建 `backend\venv`、安装 Python 与前端依赖，并构建前端。该过程不包含业务图像、SQLite 数据库和私有训练权重。

## 首次账号

空数据库首次执行部署脚本时会创建以下三个演示账号：

| 角色 | 用户名 | 初始密码 |
| --- | --- | --- |
| 业务员 | `operator` | `operator123` |
| 审计员 | `auditor` | `auditor123` |
| 系统管理员 | `admin` | `admin123` |

管理员登录后进入“系统大盘”，可创建、停用和重置业务员、审计员及管理员账号。若数据库已经存在任何用户，部署脚本不会创建或覆盖上述账号。

这些密码是公开的演示默认值，只适用于本地测试。正式部署前必须通过管理员账号为所有用户设置随机强密码，并限制 `backend\.env` 的读取权限。

## 生产配置

将 `backend\.env.example` 复制为 `backend\.env`，设置随机 `SECRET_KEY`、`INIT_KEY`，并将 `DEBUG=false`。不要把 `.env`、`backend\data_storage` 或含业务数据的模型权重提交到仓库。

## 模型文件

基础 YOLO 与 SAM 权重位于 `backend\models`。训练后的 `best_industrial.pt`、`best_unet.pth` 属于业务模型，应通过受控模型仓库或离线介质放入该目录后再启动服务。

## 发布包

在通过测试并提交后执行：

```powershell
.\deploy\Build-Release.ps1 -Version v2.0.0
```

脚本使用 Git 已提交内容生成 `release\industrial-vision-platform-v2.0.0.zip`，不会打入虚拟环境、业务数据、缓存和未提交文件。
