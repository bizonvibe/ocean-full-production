"""Exercise the production credentials without ordering narration or touching films."""
import sys
import uuid

from botocore.exceptions import ClientError

from video.scripts import tts_lumean, upload_r2


def check_voice():
    if not tts_lumean.KEY:
        raise ValueError("missing secret")
    permissions = set((tts_lumean.api('/key') or {}).get('permissions', []))
    needed = {'templates.read', 'orders.read', 'orders.write', 'orders.download'}
    if '*' not in permissions and not needed.issubset(permissions):
        raise ValueError('missing permissions: ' + ', '.join(sorted(needed - permissions)))
    templates = tts_lumean.query('/templates', search=tts_lumean.TEMPLATE, per_page=30)
    found = any(t.get('name') == tts_lumean.TEMPLATE for t in tts_lumean.items(templates))
    if not found and not permissions.intersection({'*', 'templates.write'}):
        raise ValueError('template missing, templates.write required for initial setup')
    print('Lumean: authenticated, order permissions verified, template ' +
          ('found' if found else 'will be created on first use'))


def check_storage():
    s3, bucket = upload_r2.client()
    s3.list_objects_v2(Bucket=bucket, MaxKeys=1)
    key = 'ocean-full-production/.checks/' + uuid.uuid4().hex
    payload = b'ocean storage check'
    s3.put_object(Bucket=bucket, Key=key, Body=payload)
    try:
        result = s3.get_object(Bucket=bucket, Key=key)
        if result['Body'].read() != payload:
            raise ValueError('round-trip mismatch')
    finally:
        s3.delete_object(Bucket=bucket, Key=key)
    print('R2: list, write, read and cleanup passed')


def main():
    failed = False
    for name, check in [('Lumean', check_voice), ('R2', check_storage)]:
        try:
            check()
        except (Exception, SystemExit) as error:
            failed = True
            # Response bodies, host names and signed URLs must stay out of CI logs.
            reason = type(error).__name__
            if isinstance(error, tts_lumean.APIError):
                reason = f'HTTP {error.status}'
            elif isinstance(error, ClientError):
                reason = error.response['Error']['Code']
            elif type(error) is ValueError or isinstance(error, SystemExit):
                reason = str(error)
            print(f'::error::{name}: {reason}')
    return int(failed)


if __name__ == '__main__':
    sys.exit(main())
