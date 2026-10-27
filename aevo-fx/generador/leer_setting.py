"""Load Fusion .setting files (Lua table syntax) into Python dicts via lupa."""
import lupa

PRELUDE = r'''
local function tag(name, arg)
  if type(arg) == "table" then
    arg.__ctor = name
    return arg
  end
  return { __ctor = name, __val = arg }
end
local ctor_mt = {}
local function make_ctor(name)
  return setmetatable({ __name = name }, ctor_mt)
end
ctor_mt.__call = function(self, arg)
  if arg == nil then
    return function(t) return tag(self.__name, t) end
  end
  return tag(self.__name, arg)
end
ctor_mt.__index = function(self, k)
  return make_ctor(rawget(self, "__name") .. "." .. k)
end
local env = {}
setmetatable(env, { __index = function(_, k)
  if k == "math" then return math end
  return make_ctor(k)
end })
function __load_setting(src, chunkname)
  local f, err = load("return " .. src, chunkname, "t", env)
  if not f then return nil, err end
  local ok, res = pcall(f)
  if not ok then return nil, res end
  return res, nil
end
'''

_rt = None
def runtime():
    global _rt
    if _rt is None:
        _rt = lupa.LuaRuntime(unpack_returned_tuples=True)
        _rt.execute(PRELUDE)
    return _rt

def to_py(obj, depth=0):
    if depth > 200:
        raise RecursionError
    if lupa.lua_type(obj) == 'table':
        d = {}
        for k, v in obj.items():
            d[k] = to_py(v, depth + 1)
        return d
    return obj

def load_setting(text, name="setting"):
    rt = runtime()
    res, err = rt.globals().__load_setting(text, name)
    if res is None:
        raise SyntaxError(str(err))
    return to_py(res)

def iter_tools(tools_table, path=()):
    """Yield (path, tool_name, tool_dict) recursively through groups/macros."""
    if not isinstance(tools_table, dict):
        return
    for name, tool in tools_table.items():
        if name == '__ctor' or not isinstance(tool, dict):
            continue
        yield path, name, tool
        sub = tool.get('Tools')
        if isinstance(sub, dict):
            yield from iter_tools(sub, path + (name,))
