# services/knowledge_service.py

import numpy as np
import faiss
from typing import List, Dict, Tuple, Optional
from db.db_router import DatabaseRouter
from .text_embedding import embed_input
import logging

logger = logging.getLogger(__name__)


class KnowledgeService:
    """知识库服务类 - 结合数据库存储和向量检索"""

    def __init__(self, db_path: str = 'sqlite:///data/smart_appointment.db'):
        # 使用统一的DatabaseRouter，符合架构设计
        self.db_router = DatabaseRouter(db_path)
        self.db = self.db_router.knowledge  # 通过router访问knowledge repository
        self.index = None
        self.document_ids = []  # 维护文档ID与索引位置的映射
        self.initialized = False

        # 默认知识库内容
        self.default_knowledge = [
            {
                "content": "我们健身房的营业时间是每天上午8点到晚上10点，全年无休，方便您随时开启训练。",
                "category": "营业时间",
                "keywords": ["营业时间", "开门", "关门", "几点", "时间"]
            },
            {
                "content": "我们提供多种健身服务：1对1私教课（300元/节）、精品团操课（80元/节）、单人次卡（100元/次）、月度体验卡（399元/月）。",
                "category": "服务项目",
                "keywords": ["服务", "健身", "私教", "价格", "收费", "多少钱"]
            },
            {
                "content": "我们有专业的男女教练为您服务。所有教练都持有国家职业资格或行业国际认证证书。您可以根据个人需求和喜好选择男教练或女教练。",
                "category": "教练信息",
                "keywords": ["教练", "私教", "男", "女", "专业", "资格"]
            },
            {
                "content": "我们店的位置位于上海市杨浦区四平路1224号，交通便利，地铁2号线A口向北步行100米即可到达。",
                "category": "门店地址",
                "keywords": ["地址", "门店信息", "到达方式", "交通"]
            },
            {
                "content": "1对1私人教练课能够根据您的体测数据量身定制减脂增肌方案，纠正运动动作，避免运动损伤。特别适合健身小白和有进阶需求的爱好者。",
                "category": "服务介绍",
                "keywords": ["私教课", "效果", "作用", "好处", "适合"]
            },
            {
                "content": "精品燃脂团操课专门针对心肺提升和全身塑形，能有效带动运动气氛，打破枯燥。特别推荐给喜欢社群氛围、想高效减脂的人群。",
                "category": "服务介绍",
                "keywords": ["团操课", "燃脂", "氛围", "减脂", "运动"]
            },
            {
                "content": "运动表现与拉伸课通过针对性的主动与被动拉伸，能够缓解高强度训练后的肌肉紧张，改善关节活动度并加速身体恢复。",
                "category": "服务介绍",
                "keywords": ["拉伸课", "恢复", "放松", "关节", "疲劳"]
            },
            {
                "content": "我们的教练团队均拥有3年以上的执教经验，定期接受行业最新课程体系培训。我们注重会员的运动安全与体验，力求为您提供最科学的健身指导。",
                "category": "服务质量",
                "keywords": ["经验", "专业", "培训", "质量", "安全"]
            },
            {
                "content": "如需取消或更改已预约的私教课程，请提前至少2小时通知您的教练。临时取消或无故旷课将会照常扣除该课时。",
                "category": "预约政策",
                "keywords": ["取消", "更改", "改期", "退约", "政策"]
            },
            {
                "content": "我们提供会员卡服务，办理年卡可获赠3节私教课，充值5000元储值卡送600元。会员还享有高峰期入场优先权和生日专属礼包。",
                "category": "会员服务",
                "keywords": ["会员", "充值", "优惠", "折扣", "生日"]
            }
        ]

    async def initialize(self):
        """初始化知识库服务"""
        try:
            # 检查数据库中是否已有数据
            existing_docs = self.db.get_all_documents()

            if not existing_docs:
                logger.info("数据库为空，初始化默认知识库")
                await self._create_default_knowledge()
            else:
                logger.info(f"从数据库加载了 {len(existing_docs)} 条知识")

            # 构建向量索引
            await self._build_vector_index()
            self.initialized = True
            logger.info("知识库服务初始化完成")

        except Exception as e:
            logger.error(f"知识库服务初始化失败: {e}")
            raise

    async def _create_default_knowledge(self):
        """创建默认知识库"""
        for knowledge in self.default_knowledge:
            try:
                # 生成嵌入向量
                text_for_embedding = f"{knowledge['content']} {' '.join(knowledge['keywords'])}"
                embedding = embed_input(text_for_embedding)

                # 保存到数据库
                self.db.add_document(
                    content=knowledge['content'],
                    category=knowledge['category'],
                    keywords=knowledge['keywords'],
                    embedding=embedding
                )
                logger.debug(f"添加默认知识: {knowledge['content'][:50]}...")

            except Exception as e:
                logger.error(f"添加默认知识失败: {e}")

    async def _build_vector_index(self):
        """构建向量索引"""
        try:
            documents = self.db.get_all_documents()
            if not documents:
                logger.warning("没有文档可用于构建索引")
                return

            embeddings = []
            self.document_ids = []

            for doc in documents:
                if doc.get('embedding'):
                    embeddings.append(doc['embedding'])
                    self.document_ids.append(doc['id'])
                else:
                    # 如果没有嵌入向量，生成一个
                    logger.warning(f"文档 {doc['id']} 缺少嵌入向量，正在生成...")
                    text_for_embedding = f"{doc['content']} {' '.join(doc.get('keywords', []))}"
                    embedding = embed_input(text_for_embedding)

                    # 更新数据库
                    self.db.update_document(doc['id'], embedding=embedding)

                    embeddings.append(embedding)
                    self.document_ids.append(doc['id'])

            if embeddings:
                # 创建FAISS索引
                embeddings_array = np.array(embeddings).astype('float32')
                dimension = embeddings_array.shape[1]
                self.index = faiss.IndexFlatIP(dimension)  # 内积相似度
                self.index.add(embeddings_array)
                logger.info(f"构建向量索引完成，包含 {len(embeddings)} 个向量")
            else:
                logger.warning("没有有效的嵌入向量，无法构建索引")

        except Exception as e:
            logger.error(f"构建向量索引失败: {e}")
            raise

    async def search(self, query: str, top_k: int = 3, category: str = None) -> List[Dict]:
        """搜索相关文档"""
        if not self.initialized or self.index is None:
            logger.warning("知识库服务未初始化或索引不可用")
            return []

        try:
            # 生成查询的嵌入向量
            query_embedding = embed_input(query)
            query_array = np.array([query_embedding]).astype('float32')

            # 向量搜索
            scores, indices = self.index.search(query_array, min(top_k * 2, len(self.document_ids)))  # 多检索一些候选

            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < len(self.document_ids):
                    doc_id = self.document_ids[idx]
                    doc = self.db.get_document(doc_id)

                    if doc:
                        # 如果指定了分类过滤
                        if category and doc.get('category') != category:
                            continue

                        doc['score'] = float(score)
                        doc['rank'] = len(results) + 1
                        results.append(doc)

                        # 达到所需数量就停止
                        if len(results) >= top_k:
                            break

            return results

        except Exception as e:
            logger.error(f"搜索知识库失败: {e}")
            return []

    async def add_document(self, content: str, category: str, keywords: List[str] = None) -> bool:
        """添加新文档"""
        try:
            if keywords is None:
                keywords = []

            # 生成嵌入向量
            text_for_embedding = f"{content} {' '.join(keywords)}"
            embedding = embed_input(text_for_embedding)

            # 保存到数据库
            doc_id = self.db.add_document(content, category, keywords, embedding)

            # 重建索引
            await self._build_vector_index()

            logger.info(f"成功添加文档 {doc_id}: {content[:50]}...")
            return True

        except Exception as e:
            logger.error(f"添加文档失败: {e}")
            return False

    async def update_document(self, doc_id: int, content: str = None, category: str = None,
                              keywords: List[str] = None) -> bool:
        """更新文档"""
        try:
            # 如果更新了内容或关键词，需要重新生成嵌入向量
            embedding = None
            if content is not None or keywords is not None:
                # 获取当前文档信息
                current_doc = self.db.get_document(doc_id)
                if not current_doc:
                    return False

                # 使用新值或保持原值
                final_content = content if content is not None else current_doc['content']
                final_keywords = keywords if keywords is not None else current_doc.get('keywords', [])

                # 生成新的嵌入向量
                text_for_embedding = f"{final_content} {' '.join(final_keywords)}"
                embedding = embed_input(text_for_embedding)

            # 更新数据库
            success = self.db.update_document(doc_id, content, category, keywords, embedding)

            if success and embedding is not None:
                # 重建索引
                await self._build_vector_index()

            return success

        except Exception as e:
            logger.error(f"更新文档失败: {e}")
            return False

    async def delete_document(self, doc_id: int, soft_delete: bool = True) -> bool:
        """删除文档"""
        try:
            success = self.db.delete_document(doc_id, soft_delete)

            if success:
                # 重建索引
                await self._build_vector_index()

            return success

        except Exception as e:
            logger.error(f"删除文档失败: {e}")
            return False

    def get_all_documents(self, include_inactive: bool = False) -> List[Dict]:
        """获取所有文档"""
        return self.db.get_all_documents(include_inactive)

    def get_document(self, doc_id: int) -> Dict:
        """获取指定文档"""
        return self.db.get_document(doc_id)

    def get_all_categories(self) -> List[str]:
        """获取所有分类"""
        return self.db.get_all_categories()

    def get_documents_count(self) -> int:
        """获取文档总数"""
        return self.db.get_documents_count()

    def search_by_category(self, category: str) -> List[Dict]:
        """按分类搜索文档"""
        return self.db.search_documents_by_category(category)

    def search_by_keywords(self, keywords: List[str]) -> List[Dict]:
        """按关键词搜索文档"""
        return self.db.search_documents_by_keywords(keywords)
