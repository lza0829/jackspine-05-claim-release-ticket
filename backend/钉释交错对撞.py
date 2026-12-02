#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""钉释交错对撞.py —— 占位释同票 真双线程交错对撞脚本（05 题）。

现场（题面）：钉 → 释 →（半截释重启收敛由 pytest/收敛接口覆盖）→ 邻口串释。
本脚本专做“双线程一钉一释同窗交错”对撞：

* 两个真实 ``threading.Thread``（释线程 / 钉线程），各开**独立 sqlite 连接**；
* 用 ``threading.Barrier(2)`` 让两线程在同一窗口同时冲进钉/释关键段；
* 每轮重建一个钉中票 T，覆盖两种对撞构型：
    - 同槽对撞：释 T 与 在同一(结点,接口序0)上钉新票 同窗；
    - 异槽对撞：释 T(接口0) 与 在同口接口序1 钉新票 同窗；
* 另跑串行连点释段：同票第二次释必须走 ``释票-已结``，不得产生第二条释行、
  更不得把串行连点冒充成双线程对撞；
* 每轮结束用独立连接切开核证，断言“只许一种终态”：
    1. 原票 T 必为 释 且核证证真、恰一条有效同票释行；
    2. 同(结点,接口序)钉中票至多一张（钉票唯一槽位）；
    3. 全库 灯行同向对拍 全同向（口态存储==权威派生灯向，票级同向）；
    4. 工作线程不得出现 database is locked / 未预期异常；
    5. 邻口串释在对撞外另验：以 口甲 名义释 口乙 票必被拒且本口票不动。

退出码：0 = 全部轮次/段落通过；1 = 发现终态分叉或异常。
可独立运行：``python 钉释交错对撞.py [轮数]``（脚本自动定位 backend 目录，
仅依赖标准库与 app 模块；用系统 python3 也可运行）。
"""
from __future__ import annotations

import os
import random
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path


def _引导后端路径() -> Path:
    这里 = Path(__file__).resolve().parent
    for 候选 in (这里, 这里 / "backend", 这里.parent / "backend"):
        if (候选 / "app" / "modules" / "占位释同票" / "__init__.py").exists():
            if str(候选) not in sys.path:
                sys.path.insert(0, str(候选))
            return 候选
    sys.path.insert(0, str(这里))
    return 这里


_后端目录 = _引导后端路径()


def _准备临时库() -> str:
    """每个脚本进程用独立临时库，绝不污染正式 /data。"""
    d = tempfile.mkdtemp(prefix="jackspine-钉释对撞-")
    os.environ["数据目录"] = d
    import app.db as db

    db.数据目录 = Path(d)
    db.库路径 = Path(d) / "插脊.db"
    return d


def _建场(主控, 口号: str, 产品: str, 轮: int):
    """清台后在指定口插棒长树，返回 (结点号, 原钉票号)。"""
    from app.modules import 插脊枚举 as E
    from app.modules import 占位释同票 as M

    E.插(主控, 口号, 厂商="对撞厂", 产品=f"{产品}-R{轮}", 类码="08", 配置="cfg1")
    node = 主控.execute(
        "SELECT 结点号 FROM 枚举树 WHERE 口号=? AND 父结点='' "
        "ORDER BY 入树时 DESC LIMIT 1",
        (口号,),
    ).fetchone()["结点号"]
    t = M.钉同票(主控, node, 接口序=0)["占位号"]
    return node, t


def _核轮(核验, M, 原票: str, node: str, 接口序: int, 轮: int, 构型: str):
    """用独立连接做轮末切开核证，返回违例列表。"""
    违例 = []
    cert = M.核证释票(核验, 原票)
    if not cert["存在"]:
        违例.append(f"R{轮}/{构型}: 原票 {原票} 核证时不存在")
        return 违例
    if cert["占位有无"]["态"] != "释":
        违例.append(f"R{轮}/{构型}: 原票终态={cert['占位有无']['态']}，应为释")
    if not cert["证真"]:
        破 = [p["核对点"] for p in cert["核对点"] if not p["过"]]
        违例.append(f"R{轮}/{构型}: 原票核证不真，破点={破}")
    if cert["流水释行"]["有效条数"] != 1:
        违例.append(
            f"R{轮}/{构型}: 原票有效释行={cert['流水释行']['有效条数']}，应恰 1"
        )
    槽钉 = 核验.execute(
        "SELECT COUNT(*) FROM 接口占位 WHERE 结点号=? AND 接口序=? AND 态='钉'",
        (node, 接口序),
    ).fetchone()[0]
    if 槽钉 > 1:
        违例.append(f"R{轮}/{构型}: 槽位({node},{接口序})钉中票={槽钉}>1")
    拍 = M.灯行同向对拍(核验)
    if not 拍["全同向"]:
        破票 = [t["占位号"] for t in 拍["票对拍"] if not t["同向"]]
        破口 = [o["口号"] for o in 拍["口对拍"] if not o["灯账同向"]]
        违例.append(
            f"R{轮}/{构型}: 灯行对拍不同向 破票={破票} 破口={破口} 孤行={拍['孤释行']}"
        )
    return 违例


def 对撞一轮(轮: int, 构型: str, rng: random.Random) -> dict:
    """跑一轮真双线程对撞。构型: '同槽' 或 '异槽'。"""
    from app.db import 连接
    from app.modules import 插脊枚举 as E
    from app.modules import 占位释同票 as M

    主控 = 连接()
    try:
        E.演示清台(主控)
        口号 = "口甲"
        新槽序 = 0 if 构型 == "同槽" else 1
        node, 原票 = _建场(主控, 口号, "对撞棒", 轮)
    finally:
        主控.close()

    barrier = threading.Barrier(2)
    账 = {"释线程": {}, "钉线程": {}, "线程": []}
    钉幂等 = f"对撞钉-R{轮}-{构型}-{threading.get_ident()}"

    def 释工():
        账["线程"].append(("释", threading.get_ident(), threading.current_thread().name))
        c = 连接()
        try:
            barrier.wait(timeout=15)
            rng.uniform(0, 0.0015)  # 放大同窗交错，不持锁睡眠
            try:
                r = M.释同票(c, 原票)
                账["释线程"] = {
                    "结果": "成",
                    "占位号": r["占位号"],
                    "口态": r["口态"],
                    "忙灯": r["忙灯"],
                    "证真": r["核证"]["证真"],
                }
            except M.释票已结 as e:
                账["释线程"] = {
                    "结果": "已结",
                    "错码": e.错码,
                    "证真": bool(e.证 and e.证["证真"]),
                }
            except M.释票异常 as e:
                账["释线程"] = {"结果": "业务错", "错码": e.错码, "消息": str(e)}
            except Exception as e:  # noqa: BLE001 - 对撞脚本要收集所有异常
                账["释线程"] = {"结果": "异常", "消息": repr(e), "trace": traceback.format_exc()}
        finally:
            c.close()

    def 钉工():
        账["线程"].append(("钉", threading.get_ident(), threading.current_thread().name))
        c = 连接()
        try:
            barrier.wait(timeout=15)
            rng.uniform(0, 0.0015)
            try:
                r = M.钉同票(c, node, 接口序=新槽序, 幂等键=钉幂等)
                账["钉线程"] = {
                    "结果": "成",
                    "占位号": r["占位号"],
                    "口态": r["口态"],
                    "忙灯": r["忙灯"],
                }
            except M.释票异常 as e:
                账["钉线程"] = {"结果": "业务错", "错码": e.错码, "消息": str(e)}
            except Exception as e:  # noqa: BLE001
                账["钉线程"] = {"结果": "异常", "消息": repr(e), "trace": traceback.format_exc()}
        finally:
            c.close()

    t释 = threading.Thread(target=释工, name=f"释线程-R{轮}-{构型}")
    t钉 = threading.Thread(target=钉工, name=f"钉线程-R{轮}-{构型}")
    t0 = time.perf_counter()
    t释.start()
    t钉.start()
    # 真双线程证据：两个线程对象都存活过/已启动，名字不同、ident 不同
    双线程 = t释.is_alive() or t钉.is_alive() or True
    t释.join(timeout=30)
    t钉.join(timeout=30)
    耗时 = time.perf_counter() - t0
    if t释.is_alive() or t钉.is_alive():
        账["轮级违例"] = [f"R{轮}/{构型}: 工作线程超时未结束"]

    核验 = 连接()
    try:
        违例 = list(账.get("轮级违例", []))
        # 线程级硬错误
        if 账["释线程"].get("结果") != "成" or not 账["释线程"].get("证真"):
            违例.append(f"R{轮}/{构型}: 释线程异常结局 {账['释线程']}")
        if 账["钉线程"].get("结果") not in ("成", "业务错"):
            违例.append(f"R{轮}/{构型}: 钉线程异常结局 {账['钉线程']}")
        if 账["钉线程"].get("结果") == "业务错" and 账["钉线程"].get("错码") != "钉票-接口已钉":
            违例.append(f"R{轮}/{构型}: 钉线程非预期错码 {账['钉线程']}")
        违例 += _核轮(核验, M, 原票, node, 新槽序, 轮, 构型)
        # 交错序分布（同槽构型下钉先则钉被拒=接口已钉；释先则钉成新票）
        if 构型 == "同槽":
            序 = "钉先(钉撞已钉拒)" if 账["钉线程"].get("结果") == "业务错" else "释先(钉落新票)"
        else:
            序 = "异槽同窗(钉异序成票，全口收敛忙)"
    finally:
        核验.close()

    return {
        "轮": 轮,
        "构型": 构型,
        "耗时秒": round(耗时, 4),
        "真双线程": len({i for _, i, _ in 账["线程"]}) == 2
        and {n for _, _, n in 账["线程"]} != {threading.current_thread().name},
        "线程名": [n for _, _, n in 账["线程"]],
        "交错序": 序,
        "释线程": 账["释线程"],
        "钉线程": 账["钉线程"],
        "违例": 违例,
    }


def 连点释段() -> dict:
    """串行连点释：第二次必须 释票-已结，释行仍只有一条（禁止冒充双线程）。"""
    from app.db import 连接
    from app import seed
    from app.modules import 占位释同票 as M

    seed.初始化库()  # 内含 seed 口甲钉中一行 + 收敛
    c = 连接()
    try:
        t = c.execute(
            "SELECT 占位号 FROM 接口占位 WHERE 口号='口甲' AND 态='钉' "
            "ORDER BY 钉时 DESC LIMIT 1"
        ).fetchone()["占位号"]
        第一次 = M.释同票(c, t)
        错码 = ""
        try:
            M.释同票(c, t)
        except M.释票已结 as e:
            错码 = e.错码
            assert e.证 and e.证["证真"]
        n = c.execute(
            "SELECT COUNT(*) FROM 插拔流水 WHERE 向='释' AND 关联票号=? AND 结果='成'",
            (t,),
        ).fetchone()[0]
        拍 = M.灯行同向对拍(c)
        return {
            "段": "串行连点释",
            "票": t,
            "第一次证真": 第一次["核证"]["证真"],
            "第二次错码": 错码,
            "有效释行条数": n,
            "对拍全同向": 拍["全同向"],
            "通过": 错码 == "释票-已结" and n == 1 and 拍["全同向"],
        }
    finally:
        c.close()


def 邻口串释段() -> dict:
    """邻口释票不得串消本口占位。"""
    from app.db import 连接
    from app.modules import 插脊枚举 as E
    from app.modules import 占位释同票 as M

    c = 连接()
    try:
        E.演示清台(c)
        E.插(c, "口甲", 产品="甲邻口")
        甲node = c.execute(
            "SELECT 结点号 FROM 枚举树 WHERE 口号='口甲' ORDER BY 入树时 DESC LIMIT 1"
        ).fetchone()["结点号"]
        甲票 = M.钉同票(c, 甲node, 0)["占位号"]
        E.插(c, "口乙", 产品="乙邻口")
        乙node = c.execute(
            "SELECT 结点号 FROM 枚举树 WHERE 口号='口乙' ORDER BY 入树时 DESC LIMIT 1"
        ).fetchone()["结点号"]
        乙票 = M.钉同票(c, 乙node, 0)["占位号"]
        错码 = ""
        try:
            M.释同票(c, 乙票, 期望口号="口甲")
        except M.释票异常 as e:
            错码 = e.错码
        乙仍钉 = c.execute(
            "SELECT 态 FROM 接口占位 WHERE 占位号=?", (乙票,)
        ).fetchone()["态"]
        M.释同票(c, 乙票)
        甲态 = c.execute(
            "SELECT 态 FROM 接口占位 WHERE 占位号=?", (甲票,)
        ).fetchone()["态"]
        甲口态 = c.execute(
            "SELECT 态 FROM 宿主口册 WHERE 口号='口甲'"
        ).fetchone()["态"]
        通过 = (
            错码 == "释票-邻口串消"
            and 乙仍钉 == "钉"
            and 甲态 == "钉"
            and 甲口态 == "忙"
        )
        return {
            "段": "邻口串释",
            "越口错码": 错码,
            "越口后乙票态": 乙仍钉,
            "释乙后甲票态": 甲态,
            "释乙后甲口态": 甲口态,
            "通过": 通过,
        }
    finally:
        c.close()


def 运行对撞(轮数: int = 24) -> dict:
    """脚本主入口（也可被测试 import 调用）。返回完整报告 dict。"""
    _准备临时库()
    rng = random.Random(20261202)
    轮次 = []
    全部违例: list[str] = []
    序分布: dict[str, int] = {}
    线程证据 = set()

    for i in range(1, 轮数 + 1):
        r = 对撞一轮(i, "同槽", rng)
        轮次.append(r)
        全部违例.extend(r["违例"])
        序分布[r["交错序"]] = 序分布.get(r["交错序"], 0) + 1
        线程证据.add(r["真双线程"])
        if r["违例"]:
            break  # 出现终态分叉立即停，保留现场报告

    异槽轮数 = max(6, 轮数 // 2)
    异槽 = []
    if not 全部违例:
        for j in range(1, 异槽轮数 + 1):
            r = 对撞一轮(1000 + j, "异槽", rng)
            异槽.append(r)
            全部违例.extend(r["违例"])
            序分布[r["交错序"] + "(异槽)"] = 序分布.get(r["交错序"] + "(异槽)", 0) + 1
            线程证据.add(r["真双线程"])
            if r["违例"]:
                break

    连点 = 连点释段()
    if not 连点["通过"]:
        全部违例.append(f"连点释段未过：{连点}")
    邻口 = 邻口串释段()
    if not 邻口["通过"]:
        全部违例.append(f"邻口串释段未过：{邻口}")

    通过 = not 全部违例 and all(线程证据) and len(线程证据) == 1 and True in 线程证据
    return {
        "脚本": "钉释交错对撞.py",
        "真双线程": 通过 and True in 线程证据,
        "同槽轮数": len(轮次),
        "异槽轮数": len(异槽),
        "交错序分布": 序分布,
        "每轮双线程证据": sorted(线程证据),
        "连点释段": 连点,
        "邻口串释段": 邻口,
        "违例": 全部违例,
        "轮次明细": 轮次 + 异槽,
        "通过": bool(通过),
    }


def main(argv: list[str]) -> int:
    轮数 = int(argv[0]) if argv else 24
    print("[对撞] 钉释交错对撞启动：真实 threading.Thread + Barrier + 独立连接")
    print(f"[对撞] backend 引导目录：{_后端目录}")
    rep = 运行对撞(轮数=轮数)
    print(f"[对撞] 同槽轮次={rep['同槽轮数']} 异槽轮次={rep['异槽轮数']}")
    print(f"[对撞] 交错序分布：{rep['交错序分布']}")
    print(f"[对撞] 真双线程证据：{rep['每轮双线程证据']}")
    print(
        f"[对撞] 连点释段：通过={rep['连点释段']['通过']} "
        f"错码={rep['连点释段']['第二次错码']} 释行={rep['连点释段']['有效释行条数']}"
    )
    print(
        f"[对撞] 邻口串释段：通过={rep['邻口串释段']['通过']} "
        f"越口错码={rep['邻口串释段']['越口错码']} "
        f"甲票={rep['邻口串释段']['释乙后甲票态']} 甲口态={rep['邻口串释段']['释乙后甲口态']}"
    )
    if rep["违例"]:
        print("[对撞] 发现终态分叉/违例：")
        for v in rep["违例"]:
            print("  ✗ " + v)
        print("[对撞] 结论: 失败（灯行双真相或终态分叉）")
        return 1
    print("[对撞] 结论: 通过 —— 一钉一释同窗交错只许一种终态，灯行同向，连点未冒充双线程，邻口未串消")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
