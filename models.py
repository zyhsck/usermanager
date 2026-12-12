"""用户数据表模型（一体化版本）。

原仓库缺少此文件，index.py / common/db_setup.py 都会导入它，导致项目无法启动。
本文件同时提供 UserData 的常用操作，兼容原 __pycache__ 中的方法签名。
"""

from datetime import datetime

from common.db_instance import db


class UserData(db.Model):
    __tablename__ = 'user_data'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(150), nullable=False, index=True)
    data_key = db.Column(db.String(50), nullable=False, index=True)
    data_value = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'data_key', name='uq_user_data_key'),
    )

    @classmethod
    def add_data(cls, user_id=None, data_key=None, data_value=None, username=None, **kwargs):
        """新增一条用户数据。user_id / username 二选一即可（兼容旧调用）。"""
        user_id = user_id or username or kwargs.get('target_username')
        if not user_id or not data_key:
            return {'error': '缺少 user_id 或 data_key'}
        existing = cls.query.filter_by(user_id=user_id, data_key=data_key).first()
        if existing:
            return {'error': '数据已存在'}
        new_data = cls(user_id=user_id, data_key=data_key, data_value=data_value)
        try:
            db.session.add(new_data)
            db.session.commit()
            return new_data
        except Exception as e:
            db.session.rollback()
            return {'error': str(e)}

    @classmethod
    def get_data(cls, username=None, data_key=None, user_id=None):
        user_id = user_id or username
        query = cls.query.filter_by(user_id=user_id) if user_id else cls.query
        if data_key:
            query = query.filter_by(data_key=data_key)
        return query.all()

    @classmethod
    def delete_data(cls, username=None, data_key=None, user_id=None):
        user_id = user_id or username
        data = cls.query.filter_by(user_id=user_id, data_key=data_key).first()
        if not data:
            return False, '数据不存在'
        try:
            db.session.delete(data)
            db.session.commit()
            return True, '删除成功'
        except Exception as e:
            db.session.rollback()
            return False, str(e)

    @classmethod
    def admin_get_all_data(cls):
        return cls.query.all()

    @classmethod
    def admin_delete_data(cls, username=None, data_key=None, user_id=None):
        return cls.delete_data(username=username, data_key=data_key, user_id=user_id)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'data_key': self.data_key,
            'data_value': self.data_value,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S') if self.updated_at else None,
        }


def __getattr__(name):
    """兼容 index.py 中的 `from models import User`（User 定义在 common.UserInformation）。"""
    if name == 'User':
        from common.UserInformation import User
        return User
    raise AttributeError(f'module {__name__!r} has no attribute {name!r}')
