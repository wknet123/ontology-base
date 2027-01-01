from app.services import storage
from app.config import settings
c = storage.client()
print('bucket:', settings.minio_bucket)
objs = list(c.list_objects(settings.minio_bucket, recursive=True))
print('object count:', len(objs))
for o in objs[:10]:
    print('  key:', o.object_name, '| size:', o.size)
