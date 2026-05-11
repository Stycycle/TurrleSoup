# 海龟汤项目问题列表

## 🔴 阻塞性问题

### 1. LlamaFactory API 无法启动 - transformers 版本不匹配
**环境**: LLM conda 环境
**问题**: transformers 版本为 5.8.0，但 LlamaFactory 要求 `4.55.0 <= version <= 5.2.0`
```
ImportError: transformers>=4.55.0,<=5.2.0 is required for a normal functioning of this module, but found transformers==5.8.0.
```
**状态**: 需要修复环境
**解决方案**:
```bash
conda activate LLM
pip install "transformers>=4.55.0,<=5.2.0"
```

---

### 2. vLLM 后端启动失败 - GPU 内存不足
**问题**: vLLM 加载 Qwen3-4B (7.5GB) 时内存不足
```
ValueError: No available memory for the cache blocks. Try increasing `gpu_memory_utilization`
```
**现状**: 只有 ~7.68GB RAM，模型+缓存需要更多内存
**解决方案**:
- 方案A: 降低 `gpu_memory_utilization` 到 0.5 或更低
- 方案B: 使用 CPU 模式（非常慢）
- 方案C: 增加系统内存

---

## 🟡 中优先级问题

### 3. vLLM 不支持 `--adapter` 参数
**问题**: 直接用 vLLM 命令行无法加载 LoRA 适配器
**现状**: LlamaFactory 的 `llamafactory-cli api` 方式加载 LoRA 有问题
**需要**: 使用 LlamaFactory 提供的 API 启动方式

---

### 4. 规则判断（`_keyword_judge`）永远返回"不是"
**文件**: `backend/agent/game.py`
**问题**: 子串匹配方式不够准确，无法真正理解语义
**现状**: 降级到规则判断时体验很差
**建议**: 确保 LlamaFactory API 正常工作时使用模型判断

---

## ✅ 已修复问题

1. ✅ `remaining` 重复扣减 - 答错不再额外扣
2. ✅ 默认 MODEL_NAME - 改为 `qwen3-toolcall`
3. ✅ 帮助URL硬编码 - 使用 `API_BASE`
4. ✅ `execute_tool` 参数未使用
5. ✅ `re` 模块导入位置
6. ✅ `to_dict` 包含 `bottom`
7. ✅ 游戏结束显示汤底
8. ✅ 重复 `return None` 死代码
