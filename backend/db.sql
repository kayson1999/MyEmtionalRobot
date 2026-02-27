-- 0. 用户表
CREATE TABLE `tbUser` (
    `iId`          INT             NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `sUserId`      VARCHAR(100)    NOT NULL COMMENT '用户ID（UUID）',
    `sUsername`    VARCHAR(50)     NOT NULL COMMENT '用户名',
    `sPassword`    VARCHAR(200)    NOT NULL COMMENT '密码哈希',
    `sNickname`    VARCHAR(100)    DEFAULT NULL COMMENT '昵称',
    `dCreateTime`  DATETIME        DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `dUpdateTime`  DATETIME        DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    `iStatus`      TINYINT(1)      DEFAULT 1 COMMENT '用户状态：1-正常，-1-黑名单',
    PRIMARY KEY (`iId`),
    UNIQUE KEY `uq_sUserId` (`sUserId`),
    UNIQUE KEY `uq_sUsername` (`sUsername`),
    KEY `idx_sUsername` (`sUsername`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';


-- 1. 聊天会话表
CREATE TABLE `tbChatSession` (
    `iId`          INT             NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `sSessionId`   VARCHAR(100)    NOT NULL COMMENT '会话ID',
    `sUserId`      VARCHAR(100)    DEFAULT NULL COMMENT '用户ID',
    `dCreateTime`  DATETIME        DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `dUpdateTime`  DATETIME        DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    `iActive`      TINYINT(1)      DEFAULT 1 COMMENT '是否激活：1-是，0-否',
    PRIMARY KEY (`iId`),
    UNIQUE KEY `uq_sSessionId` (`sSessionId`),
    KEY `idx_sSessionId` (`sSessionId`),
    KEY `idx_sUserId` (`sUserId`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='聊天会话表';


-- 2. 聊天消息表
CREATE TABLE `tbChatMessage` (
    `iId`                INT             NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `sSessionId`         VARCHAR(100)    DEFAULT NULL COMMENT '会话ID',
    `sUserId`            VARCHAR(100)    DEFAULT NULL COMMENT '用户ID',
    `sRole`              VARCHAR(20)     DEFAULT NULL COMMENT '角色：user, assistant, system',
    `sContent`           TEXT            COMMENT '消息内容',
    `sEmotion`           VARCHAR(50)     DEFAULT NULL COMMENT '情感标签',
    `fEmotionIntensity`  FLOAT           DEFAULT NULL COMMENT '情感强度',
    `dCreateTime`        DATETIME        DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    PRIMARY KEY (`iId`),
    KEY `idx_sSessionId` (`sSessionId`),
    KEY `idx_sUserId` (`sUserId`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='聊天消息表';


-- 3. 情感分析记录表
CREATE TABLE `tbEmotionAnalysis` (
    `iId`                INT             NOT NULL AUTO_INCREMENT COMMENT '主键ID',
    `sSessionId`         VARCHAR(100)    DEFAULT NULL COMMENT '会话ID',
    `sUserId`            VARCHAR(100)    DEFAULT NULL COMMENT '用户ID',
    `iMessageId`         BIGINT          DEFAULT NULL COMMENT '关联消息ID',
    `sEmotion`           VARCHAR(50)     DEFAULT NULL COMMENT '情感类型',
    `fEmotionIntensity`  FLOAT           DEFAULT NULL COMMENT '情感强度',
    `sKeyWords`          TEXT            COMMENT '关键词（JSON格式）',
    `sSuggestions`       TEXT            COMMENT '建议（JSON格式）',
    `dCreateTime`        DATETIME        DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    PRIMARY KEY (`iId`),
    KEY `idx_sSessionId` (`sSessionId`),
    KEY `idx_sUserId` (`sUserId`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='情感分析记录表';