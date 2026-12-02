from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db import 连接
from app.modules import 插脊枚举
from app.modules import 占位释同票 as 释票

api = APIRouter()


def _释票HTTP(e: 释票.释票异常) -> HTTPException:
    detail = {"错码": e.错码, "消息": str(e)}
    证 = getattr(e, "证", None)
    if 证 is not None:
        detail["核证"] = 证
    return HTTPException(status_code=getattr(e, "http", 400), detail=detail)


class 插入(BaseModel):
    口号: str
    厂商: str = "Acme"
    产品: str = "外设"
    类码: str = "00"
    配置: str = "cfg0"
    幂等键: str = ""


class 钉入(BaseModel):
    结点号: str
    接口序: int = 0
    幂等键: str = ""


class 口号入(BaseModel):
    口号: str = "口甲"


class 释票口入(BaseModel):
    口号: str
    占位号: str


def _rows(sql: str, args=()):
    c = 连接()
    try:
        return [dict(r) for r in c.execute(sql, args).fetchall()]
    finally:
        c.close()


@api.get("/api/健康")
def 健康():
    return {"ok": True, "名": "插脊"}


@api.get("/api/总览")
def 总览():
    c = 连接()
    try:
        return 插脊枚举.总览(c)
    finally:
        c.close()


@api.post("/api/演示清台")
def 演示清台():
    c = 连接()
    try:
        return 插脊枚举.演示清台(c)
    finally:
        c.close()


@api.post("/api/演示插棒")
def 演示插棒(body: 口号入 = 口号入()):
    c = 连接()
    try:
        return 插脊枚举.演示插棒(c, body.口号)
    except 插脊枚举.脊异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


@api.get("/api/宿主口")
def 宿主口():
    return _rows("SELECT * FROM 宿主口册 ORDER BY 口号")


@api.get("/api/插拔流水")
def 插拔流水():
    return _rows("SELECT * FROM 插拔流水 ORDER BY 记时 DESC, 流水号 DESC")


@api.get("/api/枚举树")
def 枚举树():
    return _rows("SELECT * FROM 枚举树 ORDER BY 口号, 层深, 结点号")


@api.get("/api/描述符本")
def 描述符本():
    return _rows("SELECT * FROM 描述符本 ORDER BY 结点号")


@api.get("/api/接口占位")
def 接口占位():
    return _rows("SELECT * FROM 接口占位 ORDER BY 钉时 DESC")


@api.get("/api/热拔账")
def 热拔账():
    return _rows("SELECT * FROM 热拔账 ORDER BY 记时 DESC")


@api.get("/api/空桩")
def 空桩():
    return _rows("SELECT * FROM 空桩 ORDER BY 名")


@api.post("/api/插")
def 插(body: 插入):
    c = 连接()
    try:
        return 插脊枚举.插(
            c,
            body.口号,
            厂商=body.厂商,
            产品=body.产品,
            类码=body.类码,
            配置=body.配置,
            幂等键=body.幂等键,
        )
    except 插脊枚举.脊异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


@api.post("/api/钉占位")
def 钉占位(body: 钉入):
    c = 连接()
    try:
        return 插脊枚举.钉占位(c, body.结点号, body.接口序, body.幂等键)
    except 插脊枚举.脊异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


@api.post("/api/释占位/{pid}")
def 释占位(pid: str):
    # 路径模板参数名必须 ASCII（Starlette 模板只认 [a-zA-Z_] 标识）；
    # 票号值本身含中文前缀（占-xxxx），作为路径段正常匹配。
    c = 连接()
    try:
        return 插脊枚举.释占位(c, pid)
    except 插脊枚举.脊异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


# ---------------------------------------------------------------------------
# 05 占位释同票：钉 / 释写 / GET 核证释票（分路径）/ 灯行同向对拍 / 拉起收敛
# ---------------------------------------------------------------------------
@api.post("/api/占位释同票/钉")
def 释同票钉(body: 钉入):
    c = 连接()
    try:
        return 释票.钉同票(c, body.结点号, body.接口序, body.幂等键)
    except 释票.释票异常 as e:
        raise _释票HTTP(e) from e
    finally:
        c.close()


@api.post("/api/占位释同票/释/{pid}")
def 释同票释写(pid: str):
    """释写路径：同事务翻权威票 + 写释行旁证 + 派生灯，返回自带核证。"""
    c = 连接()
    try:
        return 释票.释同票(c, pid)
    except 释票.释票异常 as e:
        raise _释票HTTP(e) from e
    finally:
        c.close()


@api.post("/api/占位释同票/释口")
def 释同票按口(body: 释票口入):
    """带口号的释写：口号与票属口不一致即邻口串消拒。"""
    c = 连接()
    try:
        return 释票.释同票(c, body.占位号, 期望口号=body.口号)
    except 释票.释票异常 as e:
        raise _释票HTTP(e) from e
    finally:
        c.close()


@api.get("/api/占位释同票/核证/{pid}")
def 核证释票(pid: str):
    """GET 核证释票：占位有无 / 流水释行 / 口态 / 核对点，四源切开。"""
    c = 连接()
    try:
        return 释票.核证释票(c, pid)
    finally:
        c.close()


@api.get("/api/释票核证/{pid}")
def 核证释票别名(pid: str):
    return 核证释票(pid)


@api.get("/api/占位释同票/对拍")
def 灯行同向对拍():
    c = 连接()
    try:
        return 释票.灯行同向对拍(c)
    finally:
        c.close()


@api.get("/api/灯行同向对拍")
def 灯行同向对拍别名():
    return 灯行同向对拍()


@api.post("/api/占位释同票/收敛")
def 释票收敛():
    """显式触发拉起收敛（半截释 -> 唯一终态）。"""
    c = 连接()
    try:
        return 释票.收敛半截释(c)
    finally:
        c.close()


@api.post("/api/拔")
def 拔(body: 口号入):
    c = 连接()
    try:
        return 插脊枚举.拔(c, body.口号)
    except 插脊枚举.脊异常 as e:
        raise HTTPException(400, str(e)) from e
    finally:
        c.close()


@api.get("/api/枚口核")
def 枚口核(口号: str | None = None):
    c = 连接()
    try:
        return 插脊枚举.枚口核(c, 口号)
    finally:
        c.close()
