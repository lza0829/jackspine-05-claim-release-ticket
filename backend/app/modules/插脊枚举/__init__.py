"""USB 宿主口枚举树与接口占位主链。"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone


class 脊异常(Exception):
    pass


def 现在() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def 新号(前缀: str) -> str:
    return f"{前缀}-{uuid.uuid4().hex[:10]}"


def 初始化(c) -> None:
    c.executescript(
        """
CREATE TABLE IF NOT EXISTS 宿主口册 (
  口号 TEXT PRIMARY KEY,
  名 TEXT NOT NULL,
  态 TEXT NOT NULL DEFAULT '空',
  冻结 TEXT NOT NULL DEFAULT '否',
  更新时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 插拔流水 (
  流水号 TEXT PRIMARY KEY,
  口号 TEXT NOT NULL,
  向 TEXT NOT NULL,
  结果 TEXT NOT NULL DEFAULT '成',
  记时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 枚举树 (
  结点号 TEXT PRIMARY KEY,
  口号 TEXT NOT NULL,
  父结点 TEXT NOT NULL DEFAULT '',
  层深 INTEGER NOT NULL DEFAULT 0,
  类码摘要 TEXT NOT NULL,
  名 TEXT NOT NULL,
  入树时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 描述符本 (
  结点号 TEXT PRIMARY KEY,
  厂商 TEXT NOT NULL,
  产品 TEXT NOT NULL,
  配置摘要 TEXT NOT NULL,
  世代 INTEGER NOT NULL DEFAULT 1,
  写时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 接口占位 (
  占位号 TEXT PRIMARY KEY,
  结点号 TEXT NOT NULL,
  口号 TEXT NOT NULL,
  接口序 INTEGER NOT NULL,
  态 TEXT NOT NULL DEFAULT '钉',
  幂等键 TEXT NOT NULL DEFAULT '',
  钉时 TEXT NOT NULL,
  释时 TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS 热拔账 (
  账号 TEXT PRIMARY KEY,
  流水号 TEXT NOT NULL,
  口号 TEXT NOT NULL,
  未释占位 TEXT NOT NULL,
  错码 TEXT NOT NULL,
  记时 TEXT NOT NULL
);
"""
    )


def 演示清台(c) -> dict:
    初始化(c)
    for t in ("热拔账", "接口占位", "描述符本", "枚举树", "插拔流水", "宿主口册"):
        c.execute(f"DELETE FROM {t}")
    ts = 现在()
    ports = [
        ("口甲", "前面板甲口"),
        ("口乙", "扩展坞乙口"),
        ("口丙", "底板丙口"),
    ]
    for 号, 名 in ports:
        c.execute(
            "INSERT INTO 宿主口册(口号,名,态,冻结,更新时) VALUES(?,?,?,?,?)",
            (号, 名, "空", "否", ts),
        )
    c.commit()
    return 总览(c)


def 总览(c) -> dict:
    return {
        "口数": c.execute("SELECT COUNT(*) FROM 宿主口册").fetchone()[0],
        "有树口": c.execute("SELECT COUNT(*) FROM 宿主口册 WHERE 态!='空'").fetchone()[0],
        "结点数": c.execute("SELECT COUNT(*) FROM 枚举树").fetchone()[0],
        "钉中占位": c.execute("SELECT COUNT(*) FROM 接口占位 WHERE 态='钉'").fetchone()[0],
        "流水行": c.execute("SELECT COUNT(*) FROM 插拔流水").fetchone()[0],
        "热拔行": c.execute("SELECT COUNT(*) FROM 热拔账").fetchone()[0],
    }


def _口(c, 口号: str):
    row = c.execute("SELECT * FROM 宿主口册 WHERE 口号=?", (口号,)).fetchone()
    if not row:
        raise 脊异常("宿主口不存在")
    return row


def 演示插棒(c, 口号: str = "口甲") -> dict:
    """0-1：插 → 长树 → 钉接口0。"""
    插(c, 口号, 厂商="DemoVid", 产品="存储棒甲", 类码="08", 配置="cfg1")
    树 = c.execute(
        "SELECT 结点号 FROM 枚举树 WHERE 口号=? AND 父结点='' ORDER BY 入树时 DESC LIMIT 1",
        (口号,),
    ).fetchone()
    if not 树:
        raise 脊异常("枚举树未生成")
    钉占位(c, 树["结点号"], 接口序=0)
    return 总览(c)


def 插(
    c,
    口号: str,
    厂商: str = "Acme",
    产品: str = "外设",
    类码: str = "00",
    配置: str = "cfg0",
    幂等键: str = "",
) -> dict:
    port = _口(c, 口号)
    if port["冻结"] == "是":
        raise 脊异常("宿主口已冻结")
    if port["态"] != "空":
        流水号 = 新号("流水")
        ts = 现在()
        c.execute(
            "INSERT INTO 插拔流水(流水号,口号,向,结果,记时) VALUES(?,?,?,?,?)",
            (流水号, 口号, "插", "拒", ts),
        )
        c.commit()
        raise 脊异常("同口已有树")
    ts = 现在()
    流水号 = 新号("流水")
    结点号 = 新号("结")
    c.execute(
        "INSERT INTO 插拔流水(流水号,口号,向,结果,记时) VALUES(?,?,?,?,?)",
        (流水号, 口号, "插", "成", ts),
    )
    c.execute(
        "INSERT INTO 枚举树(结点号,口号,父结点,层深,类码摘要,名,入树时) VALUES(?,?,?,?,?,?,?)",
        (结点号, 口号, "", 0, 类码, 产品, ts),
    )
    c.execute(
        "INSERT INTO 描述符本(结点号,厂商,产品,配置摘要,世代,写时) VALUES(?,?,?,?,?,?)",
        (结点号, 厂商, 产品, 配置, 1, ts),
    )
    c.execute(
        "UPDATE 宿主口册 SET 态=?, 更新时=? WHERE 口号=?",
        ("有树", ts, 口号),
    )
    c.commit()
    return {"流水号": 流水号, "结点号": 结点号, "口号": 口号, "态": "有树"}


def 钉占位(c, 结点号: str, 接口序: int = 0, 幂等键: str = "") -> dict:
    node = c.execute("SELECT * FROM 枚举树 WHERE 结点号=?", (结点号,)).fetchone()
    if not node:
        raise 脊异常("结点不存在")
    port = _口(c, node["口号"])
    if port["冻结"] == "是":
        raise 脊异常("宿主口已冻结")
    if 幂等键:
        old = c.execute(
            "SELECT * FROM 接口占位 WHERE 幂等键=? AND 态='钉'", (幂等键,)
        ).fetchone()
        if old:
            return dict(old)
    clash = c.execute(
        "SELECT * FROM 接口占位 WHERE 结点号=? AND 接口序=? AND 态='钉'",
        (结点号, 接口序),
    ).fetchone()
    if clash:
        raise 脊异常("接口序已钉")
    ts = 现在()
    占位号 = 新号("占")
    c.execute(
        "INSERT INTO 接口占位(占位号,结点号,口号,接口序,态,幂等键,钉时,释时) VALUES(?,?,?,?,?,?,?,?)",
        (占位号, 结点号, node["口号"], 接口序, "钉", 幂等键 or "", ts, ""),
    )
    c.execute(
        "UPDATE 宿主口册 SET 态=?, 更新时=? WHERE 口号=?",
        ("忙", ts, node["口号"]),
    )
    c.commit()
    return {"占位号": 占位号, "结点号": 结点号, "接口序": 接口序, "态": "钉"}


def 释占位(c, 占位号: str) -> dict:
    """旧释占位入口：委托 05 占位释同票模块，保证钉/释同票同终态。

    同票模块在同一事务内完成：权威占位行翻转 + 插拔流水释行旁证 +
    忙灯按唯一派生刷新，并在提交后核证。这里保留旧返回外形供老调用方使用。
    """
    from app.modules import 占位释同票

    out = 占位释同票.释同票(c, 占位号)
    return {"占位号": 占位号, "态": "释", "口态": out["口态"]}


def 拔(c, 口号: str) -> dict:
    port = _口(c, 口号)
    ts = 现在()
    流水号 = 新号("流水")
    钉中 = c.execute(
        "SELECT 占位号 FROM 接口占位 WHERE 口号=? AND 态='钉'",
        (口号,),
    ).fetchall()
    if 钉中:
        未释 = ",".join(r["占位号"] for r in 钉中)
        账号 = 新号("热拔")
        c.execute(
            "INSERT INTO 插拔流水(流水号,口号,向,结果,记时) VALUES(?,?,?,?,?)",
            (流水号, 口号, "拔", "拒", ts),
        )
        c.execute(
            "INSERT INTO 热拔账(账号,流水号,口号,未释占位,错码,记时) VALUES(?,?,?,?,?,?)",
            (账号, 流水号, 口号, 未释, "占位未释", ts),
        )
        c.execute(
            "UPDATE 宿主口册 SET 态=?, 更新时=? WHERE 口号=?",
            ("忙拔", ts, 口号),
        )
        c.commit()
        raise 脊异常("占位未释")
    c.execute(
        "INSERT INTO 插拔流水(流水号,口号,向,结果,记时) VALUES(?,?,?,?,?)",
        (流水号, 口号, "拔", "成", ts),
    )
    nodes = c.execute(
        "SELECT 结点号 FROM 枚举树 WHERE 口号=?", (口号,)
    ).fetchall()
    for n in nodes:
        c.execute("DELETE FROM 描述符本 WHERE 结点号=?", (n["结点号"],))
    c.execute("DELETE FROM 枚举树 WHERE 口号=?", (口号,))
    c.execute(
        "UPDATE 宿主口册 SET 态=?, 更新时=? WHERE 口号=?",
        ("空", ts, 口号),
    )
    c.commit()
    return {"流水号": 流水号, "口号": 口号, "态": "空"}


def 枚口核(c, 口号: str | None = None) -> dict:
    if 口号:
        ports = [dict(_口(c, 口号))]
    else:
        ports = [dict(r) for r in c.execute("SELECT * FROM 宿主口册").fetchall()]
    行 = []
    全过 = True
    for p in ports:
        口号_ = p["口号"]
        树根 = c.execute(
            "SELECT COUNT(*) FROM 枚举树 WHERE 口号=? AND 父结点=''",
            (口号_,),
        ).fetchone()[0]
        钉 = c.execute(
            "SELECT COUNT(*) FROM 接口占位 WHERE 口号=? AND 态='钉'",
            (口号_,),
        ).fetchone()[0]
        期望 = "空"
        if 树根 and 钉:
            期望 = "忙" if p["态"] != "忙拔" else "忙拔"
        elif 树根:
            期望 = "有树"
        elif 钉:
            期望 = "忙"
        过 = p["态"] == 期望 or (p["态"] == "忙拔" and 钉 > 0)
        if p["态"] == "忙拔":
            过 = 钉 > 0
        elif p["态"] == "忙":
            过 = 树根 > 0 and 钉 > 0
        elif p["态"] == "有树":
            过 = 树根 > 0 and 钉 == 0
        elif p["态"] == "空":
            过 = 树根 == 0 and 钉 == 0
        if not 过:
            全过 = False
        # 05 占位释同票：枚口核四字段同源 —— 忙灯/派生口态/有效释行
        # 全部由占位释同票的唯一派生与核证算法给出，不另起一套说法。
        from app.modules import 占位释同票 as 释票

        派生 = 释票.派生口态(c, 口号_)
        灯向 = 释票.忙灯向(钉)
        有效释行 = c.execute(
            "SELECT COUNT(*) FROM 插拔流水 WHERE 口号=? AND 向='释' AND 结果='成'",
            (口号_,),
        ).fetchone()[0]
        灯账同向 = (
            (p["态"] in ("忙", "忙拔")) == (灯向 == "亮")
            if p["态"]
            else True
        )
        if not 灯账同向:
            全过 = False
        行.append(
            {
                "口号": 口号_,
                "口态": p["态"],
                "派生口态": 派生,
                "忙灯": 灯向,
                "树根": 树根,
                "钉中": 钉,
                "有效释行": int(有效释行),
                "灯账同向": "是" if 灯账同向 else "否",
                "核对": "过" if 过 and 灯账同向 else "破",
            }
        )
    return {"全过": 全过, "行": 行}
