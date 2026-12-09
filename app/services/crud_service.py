from app.extensions import db
from app.utils.errors import NotFoundError


class CrudService:
    """Yönetici ekranlarındaki basit tablolar için ortak ekle/listele/güncelle/sil.

    İş kuralları veritabanındadır: benzersizlik, yabancı anahtarlar, CHECK
    kısıtları ve sezon fiyatı çakışma tetikleyicisi ihlal edilirse hata
    merkezi hata yöneticisinde uygun HTTP koduna (400/409) çevrilir.
    """

    def __init__(self, repository, label):
        self.repository = repository
        self.label = label

    @property
    def model(self):
        return self.repository.model

    def list(self):
        primary_key = self.model.__mapper__.primary_key[0]
        return [entity.to_dict() for entity in self.repository.list(order_by=primary_key)]

    def get(self, entity_id):
        return self._get(entity_id).to_dict()

    def create(self, data):
        entity = self.repository.add(self.model(**data))
        db.session.commit()
        return entity.to_dict()

    def update(self, entity_id, data):
        entity = self._get(entity_id)
        for key, value in data.items():
            setattr(entity, key, value)
        db.session.flush()
        db.session.commit()
        return entity.to_dict()

    def delete(self, entity_id):
        entity = self._get(entity_id)
        self.repository.delete(entity)
        db.session.commit()

    def _get(self, entity_id):
        entity = self.repository.get(entity_id)
        if entity is None:
            raise NotFoundError(f"{self.label} not found.")
        return entity
