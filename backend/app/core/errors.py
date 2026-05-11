"""统一错误码定义，供API层使用。"""


class AppError:
    """业务错误码 + 默认消息"""

    # 通用
    INTERNAL = ("INTERNAL_ERROR", 500, "服务器内部错误")
    NOT_FOUND = ("NOT_FOUND", 404, "资源不存在")
    BAD_REQUEST = ("BAD_REQUEST", 400, "请求参数错误")
    FORBIDDEN = ("FORBIDDEN", 403, "权限不足")
    UNAUTHORIZED = ("UNAUTHORIZED", 401, "未认证或令牌已过期")

    # 认证
    LOGIN_FAILED = ("LOGIN_FAILED", 401, "用户名或密码错误")
    TOKEN_EXPIRED = ("TOKEN_EXPIRED", 401, "令牌已过期")

    # 资产
    IMAGE_NOT_FOUND = ("IMAGE_NOT_FOUND", 404, "图像资产不存在或文件丢失")
    FILE_MISSING = ("FILE_MISSING", 404, "物理文件已丢失")
    INVALID_FILE_TYPE = ("INVALID_FILE_TYPE", 400, "仅支持 PNG/JPG/BMP/TIFF 格式")
    UPLOAD_FAILED = ("UPLOAD_FAILED", 500, "文件写入磁盘失败")

    # 标注
    NO_MASK_DATA = ("NO_MASK_DATA", 400, "画板上没有掩码数据")
    INVALID_STATUS_TRANSITION = ("INVALID_STATUS_TRANSITION", 400, "当前状态不允许该操作")

    # 推理
    ENGINE_CRASH = ("ENGINE_CRASH", 500, "AI 推理引擎异常")
    NO_CANDIDATE_MODEL = ("NO_CANDIDATE_MODEL", 400, "没有可用的候选模型")

    # 训练
    TRAINING_IN_PROGRESS = ("TRAINING_IN_PROGRESS", 400, "训练任务正在运行中")
    AUGMENT_IN_PROGRESS = ("AUGMENT_IN_PROGRESS", 400, "数据增强任务正在运行中")
    DATASET_MISSING = ("DATASET_MISSING", 400, "训练数据集不存在")

    # 用户
    USER_EXISTS = ("USER_EXISTS", 400, "用户名已存在")
    CANNOT_SELF_MODIFY = ("CANNOT_SELF_MODIFY", 400, "不能修改自身账号的核心属性")
    USER_HAS_ASSETS = ("USER_HAS_ASSETS", 409, "该用户关联了资产，无法物理删除")

    # 异常检测
    REF_IMAGE_SAME = ("REF_IMAGE_SAME", 400, "参考图与目标图不能是同一张")
    REF_NOT_SEALED = ("REF_NOT_SEALED", 400, "参考图必须是已封存(TRAINING_READY)状态")
