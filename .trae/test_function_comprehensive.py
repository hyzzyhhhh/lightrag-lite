"""
LightRAG 功能模块全面测试脚本

本脚本对 LightRAG 的所有核心功能模块进行全面测试，包括：
1. LLM 功能测试
2. Embedding 功能测试
3. 存储功能测试
4. 查询功能测试
5. 缓存功能测试
6. 日志功能测试
"""

import asyncio
import os
import sys
import time
import json
from datetime import datetime
from typing import Dict, List, Any

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lightrag import LightRAG, QueryParam
from lightrag.utils import EmbeddingFunc, logger
from lightrag.llm.openai import openai_complete_if_cache, openai_embed
from lightrag.exceptions import ConfigurationError, StorageNotInitializedError
import numpy as np


class FunctionTester:
    """功能模块测试器"""
    
    def __init__(self):
        self.test_results = []
        self.passed = 0
        self.failed = 0
        self.warnings = 0
        self.log_file = "function_test_results.txt"
        
        # 初始化日志文件
        with open(self.log_file, "w", encoding="utf-8") as f:
            f.write(f"LightRAG 功能模块全面测试报告\n")
            f.write(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("="*60 + "\n\n")
    
    def log(self, message: str):
        """记录日志"""
        print(message)
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(message + "\n")
    
    def pass_test(self, test_name: str, details: str = ""):
        """记录通过的测试"""
        self.passed += 1
        msg = f"   [PASS] {test_name}"
        if details:
            msg += f": {details}"
        self.log(msg)
        self.test_results.append({"test": test_name, "passed": True, "details": details})
    
    def fail_test(self, test_name: str, error: str):
        """记录失败的测试"""
        self.failed += 1
        self.log(f"   [FAIL] {test_name}: {error}")
        self.test_results.append({"test": test_name, "passed": False, "error": error})
    
    def warn(self, test_name: str, message: str):
        """记录警告"""
        self.warnings += 1
        self.log(f"   [WARN] {test_name}: {message}")
    
    # ========================================
    # 1. LLM 功能测试
    # ========================================
    
    async def test_llm_functions(self):
        """测试 LLM 功能"""
        self.log("\n" + "="*60)
        self.log("1. LLM 功能测试")
        self.log("="*60)
        
        # 测试1.1: 配置验证
        self.log("\n1.1 配置验证测试...")
        try:
            # 检查必需的环境变量
            llm_api_key = os.getenv("LLM_API_KEY")
            llm_base_url = os.getenv("LLM_BASE_URL")
            llm_model = os.getenv("LLM_MODEL_NAME", "gpt-4o-mini")
            
            if llm_api_key and llm_base_url:
                self.pass_test("LLM配置完整性", f"API Key: 已设置, Base URL: {llm_base_url}")
            else:
                self.fail_test("LLM配置完整性", "缺少必需的配置项")
                return  # 如果配置缺失，跳过后续测试
        except Exception as e:
            self.fail_test("LLM配置验证", str(e))
            return
        
        # 测试1.2: LLM API 调用
        self.log("\n1.2 LLM API 调用测试...")
        try:
            start_time = time.time()
            response = await openai_complete_if_cache(
                model=llm_model,
                prompt="请用一句话回答：1+1等于几？",
                api_key=llm_api_key,
                base_url=llm_base_url,
                timeout=30,
            )
            elapsed = time.time() - start_time
            
            if response and len(response) > 0:
                self.pass_test("LLM API调用", f"响应长度: {len(response)}, 耗时: {elapsed:.2f}秒")
            else:
                self.fail_test("LLM API调用", "响应为空")
        except Exception as e:
            self.fail_test("LLM API调用", str(e))
        
        # 测试1.3: 错误处理
        self.log("\n1.3 LLM 错误处理测试...")
        try:
            # 测试无效的API密钥
            try:
                response = await openai_complete_if_cache(
                    model=llm_model,
                    prompt="test",
                    api_key="invalid_key",
                    base_url=llm_base_url,
                    timeout=10,
                )
                self.fail_test("LLM错误处理", "应该抛出认证错误")
            except Exception as e:
                if "401" in str(e) or "Unauthorized" in str(e) or "authentication" in str(e).lower():
                    self.pass_test("LLM错误处理", "正确处理认证错误")
                else:
                    self.warn("LLM错误处理", f"错误类型不符合预期: {type(e).__name__}")
        except Exception as e:
            self.fail_test("LLM错误处理测试", str(e))
        
        # 测试1.4: 超时处理
        self.log("\n1.4 LLM 超时处理测试...")
        try:
            # 设置极短的超时时间
            start_time = time.time()
            try:
                response = await openai_complete_if_cache(
                    model=llm_model,
                    prompt="请详细解释量子计算的原理和应用",
                    api_key=llm_api_key,
                    base_url=llm_base_url,
                    timeout=1,  # 1秒超时
                )
                elapsed = time.time() - start_time
                if elapsed < 2:
                    self.warn("LLM超时处理", "请求未超时但响应很快")
                else:
                    self.pass_test("LLM超时处理", "请求在超时前完成")
            except Exception as e:
                if "timeout" in str(e).lower() or "timed out" in str(e).lower():
                    self.pass_test("LLM超时处理", "正确处理超时")
                else:
                    self.warn("LLM超时处理", f"错误类型: {type(e).__name__}")
        except Exception as e:
            self.fail_test("LLM超时处理测试", str(e))
    
    # ========================================
    # 2. Embedding 功能测试
    # ========================================
    
    async def test_embedding_functions(self):
        """测试 Embedding 功能"""
        self.log("\n" + "="*60)
        self.log("2. Embedding 功能测试")
        self.log("="*60)
        
        # 测试2.1: 配置验证
        self.log("\n2.1 Embedding 配置验证测试...")
        try:
            embedding_api_key = os.getenv("EMBEDDING_API_KEY")
            embedding_base_url = os.getenv("EMBEDDING_BASE_URL")
            embedding_model = os.getenv("EMBEDDING_MODEL_NAME", "text-embedding-3-small")
            embedding_dim = int(os.getenv("EMBEDDING_DIM", "1536"))
            
            if embedding_api_key and embedding_base_url:
                self.pass_test("Embedding配置完整性", f"维度: {embedding_dim}")
            else:
                self.fail_test("Embedding配置完整性", "缺少必需的配置项")
                return
        except Exception as e:
            self.fail_test("Embedding配置验证", str(e))
            return
        
        # 测试2.2: Embedding API 调用
        self.log("\n2.2 Embedding API 调用测试...")
        try:
            start_time = time.time()
            embeddings = await openai_embed(
                texts=["测试文本1", "测试文本2"],
                model=embedding_model,
                api_key=embedding_api_key,
                base_url=embedding_base_url,
            )
            elapsed = time.time() - start_time
            
            if embeddings is not None and len(embeddings) > 0:
                actual_dim = embeddings.shape[1] if len(embeddings.shape) > 1 else len(embeddings[0])
                self.pass_test(
                    "Embedding API调用",
                    f"形状: {embeddings.shape}, 耗时: {elapsed:.2f}秒"
                )
                
                # 验证维度
                if actual_dim == embedding_dim:
                    self.pass_test("Embedding维度正确性", f"维度: {actual_dim}")
                else:
                    self.fail_test("Embedding维度正确性", f"期望: {embedding_dim}, 实际: {actual_dim}")
            else:
                self.fail_test("Embedding API调用", "返回为空")
        except Exception as e:
            self.fail_test("Embedding API调用", str(e))
        
        # 测试2.3: 批量处理
        self.log("\n2.3 Embedding 批量处理测试...")
        try:
            batch_texts = [f"测试文本{i}" for i in range(10)]
            
            start_time = time.time()
            embeddings = await openai_embed(
                texts=batch_texts,
                model=embedding_model,
                api_key=embedding_api_key,
                base_url=embedding_base_url,
            )
            elapsed = time.time() - start_time
            
            if embeddings is not None and len(embeddings) == 10:
                self.pass_test("Embedding批量处理", f"处理10个文本耗时: {elapsed:.2f}秒")
            else:
                self.fail_test("Embedding批量处理", f"返回数量不正确: {len(embeddings) if embeddings is not None else 0}")
        except Exception as e:
            self.fail_test("Embedding批量处理", str(e))
    
    # ========================================
    # 3. 存储功能测试
    # ========================================
    
    async def test_storage_functions(self):
        """测试存储功能"""
        self.log("\n" + "="*60)
        self.log("3. 存储功能测试")
        self.log("="*60)
        
        # 测试3.1: LightRAG 初始化
        self.log("\n3.1 LightRAG 初始化测试...")
        try:
            rag = LightRAG(working_dir="./test_storage_temp")
            
            # 检查初始化前的状态
            try:
                await rag.ainsert(["测试文档"])
                self.fail_test("LightRAG初始化检查", "应该抛出StorageNotInitializedError")
            except StorageNotInitializedError:
                self.pass_test("LightRAG初始化检查", "正确抛出StorageNotInitializedError")
            except Exception as e:
                self.warn("LightRAG初始化检查", f"错误类型: {type(e).__name__}")
        except Exception as e:
            self.fail_test("LightRAG初始化测试", str(e))
            return
        
        # 测试3.2: 存储初始化
        self.log("\n3.2 存储初始化测试...")
        try:
            await rag.initialize_storages()
            self.pass_test("存储初始化", "所有存储组件初始化成功")
        except Exception as e:
            self.fail_test("存储初始化", str(e))
            return
        
        # 测试3.3: 向量存储
        self.log("\n3.3 向量存储测试...")
        try:
            # 插入测试文档
            test_docs = [
                "向量数据库支持高效的相似度搜索。",
                "知识图谱存储实体和关系信息。",
                "重排序模型对检索结果进行精细排序。",
            ]
            
            start_time = time.time()
            await rag.ainsert(test_docs)
            elapsed = time.time() - start_time
            
            self.pass_test("向量存储插入", f"插入3个文档耗时: {elapsed:.2f}秒")
        except Exception as e:
            self.fail_test("向量存储插入", str(e))
        
        # 测试3.4: 图存储
        self.log("\n3.4 图存储测试...")
        try:
            # 检查图存储中是否有数据
            # 这里通过查询来验证图存储
            result = await rag.aquery("向量数据库的作用是什么？", param=QueryParam(mode="local"))
            
            if result and len(result) > 0:
                self.pass_test("图存储查询", "图存储数据可访问")
            else:
                self.warn("图存储查询", "查询结果为空")
        except Exception as e:
            self.fail_test("图存储测试", str(e))
        
        # 清理测试数据
        try:
            import shutil
            if os.path.exists("./test_storage_temp"):
                shutil.rmtree("./test_storage_temp")
        except:
            pass
    
    # ========================================
    # 4. 查询功能测试
    # ========================================
    
    async def test_query_functions(self):
        """测试查询功能"""
        self.log("\n" + "="*60)
        self.log("4. 查询功能测试")
        self.log("="*60)
        
        # 初始化测试环境
        try:
            rag = LightRAG(working_dir="./test_query_temp")
            await rag.initialize_storages()
            
            # 插入测试数据
            test_docs = [
                "机器学习是人工智能的一个分支，它使计算机能够从数据中学习。",
                "深度学习使用神经网络处理复杂的非线性问题。",
                "自然语言处理让计算机理解和生成人类语言。",
                "计算机视觉使机器能够识别和理解图像内容。",
                "强化学习通过试错方式学习最优策略。",
            ]
            await rag.ainsert(test_docs)
        except Exception as e:
            self.fail_test("查询测试环境初始化", str(e))
            return
        
        # 测试4.1: naive 模式
        self.log("\n4.1 naive 模式查询测试...")
        try:
            start_time = time.time()
            result = await rag.aquery(
                "什么是机器学习？",
                param=QueryParam(mode="naive")
            )
            elapsed = time.time() - start_time
            
            if result and len(result) > 0:
                self.pass_test("naive模式查询", f"耗时: {elapsed:.2f}秒")
            else:
                self.fail_test("naive模式查询", "结果为空")
        except Exception as e:
            self.fail_test("naive模式查询", str(e))
        
        # 测试4.2: local 模式
        self.log("\n4.2 local 模式查询测试...")
        try:
            start_time = time.time()
            result = await rag.aquery(
                "深度学习的特点是什么？",
                param=QueryParam(mode="local")
            )
            elapsed = time.time() - start_time
            
            if result and len(result) > 0:
                self.pass_test("local模式查询", f"耗时: {elapsed:.2f}秒")
            else:
                self.fail_test("local模式查询", "结果为空")
        except Exception as e:
            self.fail_test("local模式查询", str(e))
        
        # 测试4.3: global 模式
        self.log("\n4.3 global 模式查询测试...")
        try:
            start_time = time.time()
            result = await rag.aquery(
                "人工智能有哪些主要技术？",
                param=QueryParam(mode="global")
            )
            elapsed = time.time() - start_time
            
            if result and len(result) > 0:
                self.pass_test("global模式查询", f"耗时: {elapsed:.2f}秒")
            else:
                self.fail_test("global模式查询", "结果为空")
        except Exception as e:
            self.fail_test("global模式查询", str(e))
        
        # 测试4.4: hybrid 模式
        self.log("\n4.4 hybrid 模式查询测试...")
        try:
            start_time = time.time()
            result = await rag.aquery(
                "自然语言处理的应用有哪些？",
                param=QueryParam(mode="hybrid")
            )
            elapsed = time.time() - start_time
            
            if result and len(result) > 0:
                self.pass_test("hybrid模式查询", f"耗时: {elapsed:.2f}秒")
            else:
                self.fail_test("hybrid模式查询", "结果为空")
        except Exception as e:
            self.fail_test("hybrid模式查询", str(e))
        
        # 测试4.5: mix 模式
        self.log("\n4.5 mix 模式查询测试...")
        try:
            start_time = time.time()
            result = await rag.aquery(
                "强化学习如何工作？",
                param=QueryParam(mode="mix")
            )
            elapsed = time.time() - start_time
            
            if result and len(result) > 0:
                self.pass_test("mix模式查询", f"耗时: {elapsed:.2f}秒")
            else:
                self.fail_test("mix模式查询", "结果为空")
        except Exception as e:
            self.fail_test("mix模式查询", str(e))
        
        # 清理测试数据
        try:
            import shutil
            if os.path.exists("./test_query_temp"):
                shutil.rmtree("./test_query_temp")
        except:
            pass
    
    # ========================================
    # 5. 缓存功能测试
    # ========================================
    
    async def test_cache_functions(self):
        """测试缓存功能"""
        self.log("\n" + "="*60)
        self.log("5. 缓存功能测试")
        self.log("="*60)
        
        # 测试5.1: LLM 缓存配置
        self.log("\n5.1 LLM 缓存配置测试...")
        try:
            enable_cache = os.getenv("ENABLE_LLM_CACHE", "true").lower() == "true"
            self.pass_test("LLM缓存配置", f"启用状态: {enable_cache}")
        except Exception as e:
            self.fail_test("LLM缓存配置", str(e))
        
        # 测试5.2: 缓存效果测试
        self.log("\n5.2 缓存效果测试...")
        try:
            rag = LightRAG(working_dir="./test_cache_temp")
            await rag.initialize_storages()
            
            # 第一次查询
            query = "测试缓存功能的查询"
            start_time = time.time()
            result1 = await rag.aquery(query, param=QueryParam(mode="naive"))
            time1 = time.time() - start_time
            
            # 第二次相同查询（应该命中缓存）
            start_time = time.time()
            result2 = await rag.aquery(query, param=QueryParam(mode="naive"))
            time2 = time.time() - start_time
            
            # 缓存命中时，第二次应该更快
            if time2 < time1 * 0.8:  # 至少快20%
                self.pass_test("缓存效果", f"第一次: {time1:.2f}秒, 第二次: {time2:.2f}秒")
            else:
                self.warn("缓存效果", f"缓存效果不明显: 第一次: {time1:.2f}秒, 第二次: {time2:.2f}秒")
            
            # 清理测试数据
            import shutil
            if os.path.exists("./test_cache_temp"):
                shutil.rmtree("./test_cache_temp")
        except Exception as e:
            self.fail_test("缓存效果测试", str(e))
    
    # ========================================
    # 6. 日志功能测试
    # ========================================
    
    async def test_logging_functions(self):
        """测试日志功能"""
        self.log("\n" + "="*60)
        self.log("6. 日志功能测试")
        self.log("="*60)
        
        # 测试6.1: 日志配置
        self.log("\n6.1 日志配置测试...")
        try:
            log_level = os.getenv("LOG_LEVEL", "INFO")
            log_file = os.getenv("LOG_FILENAME", "lightrag.log")
            
            self.pass_test("日志配置", f"级别: {log_level}, 文件: {log_file}")
        except Exception as e:
            self.fail_test("日志配置", str(e))
        
        # 测试6.2: 日志输出
        self.log("\n6.2 日志输出测试...")
        try:
            # 检查日志文件是否存在
            log_file = os.getenv("LOG_FILENAME", "lightrag.log")
            if os.path.exists(log_file):
                file_size = os.path.getsize(log_file)
                self.pass_test("日志文件存在", f"大小: {file_size} 字节")
            else:
                self.warn("日志文件存在", "日志文件尚未创建")
        except Exception as e:
            self.fail_test("日志输出测试", str(e))
    
    # ========================================
    # 生成测试报告
    # ========================================
    
    def generate_report(self):
        """生成测试报告"""
        self.log("\n" + "="*60)
        self.log("测试报告")
        self.log("="*60)
        
        total = self.passed + self.failed
        pass_rate = (self.passed / total * 100) if total > 0 else 0
        
        self.log(f"\n总测试数: {total}")
        self.log(f"通过: {self.passed}")
        self.log(f"失败: {self.failed}")
        self.log(f"警告: {self.warnings}")
        self.log(f"通过率: {pass_rate:.1f}%")
        
        if self.failed > 0:
            self.log("\n失败的测试:")
            for result in self.test_results:
                if not result["passed"]:
                    self.log(f"  - {result['test']}: {result.get('error', 'Unknown error')}")
        
        # 保存JSON格式报告
        report = {
            "summary": {
                "total": total,
                "passed": self.passed,
                "failed": self.failed,
                "warnings": self.warnings,
                "pass_rate": pass_rate
            },
            "details": self.test_results
        }
        
        json_file = "function_test_report.json"
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        self.log(f"\n详细报告已保存到: {json_file}")
        
        return pass_rate >= 80
    
    # ========================================
    # 运行所有测试
    # ========================================
    
    async def run_all_tests(self):
        """运行所有测试"""
        self.log("\n" + "="*60)
        self.log("LightRAG 功能模块全面测试")
        self.log("="*60)
        
        # 运行测试
        await self.test_llm_functions()
        await self.test_embedding_functions()
        await self.test_storage_functions()
        await self.test_query_functions()
        await self.test_cache_functions()
        await self.test_logging_functions()
        
        # 生成报告
        return self.generate_report()


# ========================================
# 主函数
# ========================================

async def main():
    """主函数"""
    tester = FunctionTester()
    success = await tester.run_all_tests()
    
    if success:
        print("\n✅ 功能模块测试通过！")
        return 0
    else:
        print("\n❌ 功能模块测试未完全通过，请检查失败的测试项。")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
