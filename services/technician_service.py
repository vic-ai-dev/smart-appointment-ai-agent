# utils/ai/technician_service.py

from typing import List, Dict, Any
from db.db_router import DatabaseRouter
import logging

logger = logging.getLogger(__name__)


class TechnicianService:
    """教练服务类 - 管理教练数据和默认初始化"""

    def __init__(self):
        self.db = DatabaseRouter()

        # 默认教练数据（10人，其中有两位擅长内容接近）
        self.default_technicians = [
            {
                "name": "张伟",
                "gender": "男",
                "strength": "擅长高强度间歇训练（HIIT）与急速减脂，善于通过爆发力训练提升心肺耐力，注重高能燃脂"
            },
            {
                "name": "王强",
                "gender": "男",
                "strength": "大重量抗阻训练专家，专注于职业增肌与力量举指导，精通动作力学与极限力量突破"
            },
            {
                "name": "李娜",
                "gender": "女",
                "strength": "资深普拉提与垫上核心教练，擅长通过精准控制改善体态、缓解职场久坐带来的腰酸背痛"
            },
            {
                "name": "赵敏",
                "gender": "女",
                "strength": "前国家二级游泳运动员，擅长四种泳姿教学与成人快速学会系列，专注于水性培养、长距离耐力提升及水上安全自救"
            },
            {
                "name": "刘洋",
                "gender": "男",
                "strength": "运动康复与拉伸专家，擅长运动损伤后的功能性恢复训练，能有效纠正O型腿、高低肩等体态问题"
            },
            {
                "name": "孙丽",
                "gender": "女",
                "strength": "流瑜伽与身体塑形导师，擅长通过身心结合训练提升身体柔韧性，帮助会员修饰修长肌肉线条"
            },
            {
                "name": "周杰",
                "gender": "男",
                "strength": "拳击与格斗体能教练，精通空击、打靶训练，在提升会员身体协调性、敏捷度及压力宣泄方面经验丰富"
            },
            {
                "name": "吴婷",
                "gender": "女",
                "strength": "少儿体能与青少年体测达标专家，擅长趣味性体能教学，帮助青少年提升身体素质与身高发育"
            },
            {
                "name": "郑斌",
                "gender": "男",
                "strength": "系统化营养膳食规划师兼体能教练，擅长三分练七分吃，能为会员量身定制精细的减脂增肌饮食方案"
            },
            {
                "name": "何静",
                "gender": "女",
                "strength": "维密极限塑形与极速马甲线打造，擅长精准雕刻核心及臀腿线条，深受年轻女性会员欢迎"
            }
        ]

    def initialize_default_technicians(self) -> bool:
        """初始化默认教练数据"""
        try:
            # 检查是否已有教练数据
            existing_technicians = self.db.technicians.get_all_technicians()

            if existing_technicians:
                logger.info(f"数据库中已有 {len(existing_technicians)} 位教练，跳过初始化")
                return True

            logger.info("数据库中无教练数据，开始初始化默认教练")

            # 添加默认教练
            for tech_data in self.default_technicians:
                try:
                    tech_id = self.db.technicians.add_technician(
                        name=tech_data['name'],
                        gender=tech_data['gender'],
                        strength=tech_data['strength']
                    )
                    logger.debug(f"添加教练: {tech_data['name']} (ID: {tech_id})")

                except Exception as e:
                    logger.error(f"添加教练 {tech_data['name']} 失败: {e}")
                    return False

            # 验证初始化结果
            final_count = len(self.db.technicians.get_all_technicians())
            logger.info(f"教练初始化完成，共添加 {final_count} 位教练")
            return True

        except Exception as e:
            logger.error(f"教练初始化失败: {e}")
            return False

    def get_all_technicians(self) -> List[Dict[str, Any]]:
        """获取所有教练信息"""
        return self.db.technicians.get_all_technicians()

    def get_technician_by_name(self, name: str) -> Dict[str, Any]:
        """根据姓名获取教练信息"""
        return self.db.technicians.get_technician_by_name(name)

    def get_technician_by_id(self, technician_id: int) -> Dict[str, Any]:
        """根据ID获取教练信息"""
        return self.db.technicians.get_technician_by_id(technician_id)

    def get_technician_schedules(self, technician_id: int, date) -> List[Dict[str, Any]]:
        """获取教练指定日期的排班信息"""
        return self.db.technicians.get_technician_schedules(technician_id, date)

    def is_technician_available(self, technician_id: int, start_time, end_time) -> bool:
        """检查教练在指定时间段是否可用"""
        return self.db.technicians.is_technician_available(technician_id, start_time, end_time)

    def add_technician(self, name: str, gender: str = None, strength: str = None) -> int:
        """添加新教练"""
        return self.db.technicians.add_technician(name, gender, strength)

    def get_technicians_count(self) -> int:
        """获取教练总数"""
        technicians = self.db.technicians.get_all_technicians()
        return len(technicians)

    def get_technician_by_id(self, technician_id: int) -> Dict[str, Any]:
        """根据ID获取教练信息"""
        return self.db.technicians.get_technician_by_id(technician_id)

    def get_technician_schedules(self, technician_id: int, date) -> List[Dict[str, Any]]:
        """获取教练指定日期的排班信息"""
        return self.db.technicians.get_technician_schedules(technician_id, date)

    def is_technician_available(self, technician_id: int, start_time, end_time) -> bool:
        """检查教练在指定时间段是否可用"""
        return self.db.technicians.is_technician_available(technician_id, start_time, end_time)
