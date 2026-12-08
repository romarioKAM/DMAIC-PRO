"""Cliente REST de Supabase. Las claves viven exclusivamente en el servidor."""
import requests
from uuid import UUID

ROLES = ('Administrador', 'Supervisor', 'Técnico', 'Visitante')

class APIError(Exception):
    def __init__(self, status):
        self.status = status
        super().__init__(f'Supabase: HTTP {status}')

class Supabase:
    def __init__(self, config):
        self.url = str(config['url']).rstrip('/')
        self.public = str(config['publishable_key'])
        self.secret = str(config['secret_key'])
        if not self.url.startswith('https://') or not self.public.startswith('sb_publishable_') or not self.secret.startswith('sb_secret_') or 'PEGA_AQUI' in self.public + self.secret:
            raise ValueError('Configuración de Supabase incompleta')

    def _request(self, method, path, *, token=None, privileged=False, body=None, params=None, prefer=None):
        headers = {'apikey': self.secret if privileged else self.public, 'Accept': 'application/json'}
        if token: headers['Authorization'] = 'Bearer ' + token
        if prefer: headers['Prefer'] = prefer
        try:
            r = requests.request(method, self.url + path, headers=headers, json=body, params=params, timeout=15, allow_redirects=False)
        except requests.RequestException:
            raise APIError(0) from None
        if not 200 <= r.status_code < 300:
            raise APIError(r.status_code)
        if not r.content: return None
        try: return r.json()
        except ValueError: raise APIError(502) from None

    def login(self, email, password):
        return self._request('POST', '/auth/v1/token', params={'grant_type':'password'}, body={'email':email,'password':password})

    def refresh(self, refresh_token):
        return self._request('POST', '/auth/v1/token', params={'grant_type':'refresh_token'}, body={'refresh_token':refresh_token})

    def user(self, token):
        return self._request('GET', '/auth/v1/user', token=token)

    def logout(self, token):
        return self._request('POST', '/auth/v1/logout', token=token, params={'scope':'local'})

    def active_user(self, token):
        u = self.user(token)
        meta = u.get('app_metadata') or {}
        if meta.get('dmaic_disabled') is True or meta.get('dmaic_role') not in ROLES:
            raise APIError(403)
        return u

    def _admin(self, token):
        u = self.active_user(token)
        if u['app_metadata']['dmaic_role'] != 'Administrador': raise APIError(403)
        return u

    def list_users(self, token):
        self._admin(token)
        result = []
        for page in range(1, 101):
            data = self._request('GET', '/auth/v1/admin/users', privileged=True, params={'page':page,'per_page':100})
            users = data.get('users', [])
            result.extend(users)
            if len(users) < 100: return result
        return result

    def create_user(self, token, email, name, password, role):
        self._admin(token)
        if role not in ROLES or len(password)<10 or len(name.strip())<2 or '@' not in email:
            raise ValueError('Datos de usuario inválidos')
        return self._request('POST','/auth/v1/admin/users', privileged=True, body={
            'email':email.strip().lower(), 'password':password, 'email_confirm':True,
            'user_metadata':{'nombre':name.strip()}, 'app_metadata':{'dmaic_role':role,'dmaic_disabled':False}})

    def modify_user(self, token, uid, role, disabled, name=None):
        actor = self._admin(token)
        uid = str(UUID(str(uid)))
        if uid == actor['id'] or role not in ROLES: raise APIError(403)
        old = self._request('GET',f'/auth/v1/admin/users/{uid}',privileged=True)
        meta = dict(old.get('app_metadata') or {})
        meta.update(dmaic_role=role, dmaic_disabled=bool(disabled))
        body = {'app_metadata':meta,'ban_duration':'87600h' if disabled else 'none'}
        if name is not None:
            name = self._valid_name(name)
            body['user_metadata'] = {**(old.get('user_metadata') or {}), 'nombre':name}
        return self._request('PUT',f'/auth/v1/admin/users/{uid}',privileged=True,body=body)

    @staticmethod
    def _valid_name(name):
        name = str(name).strip()
        if not 2 <= len(name) <= 100 or any(ord(c)<32 for c in name):
            raise ValueError('El nombre debe tener entre 2 y 100 caracteres.')
        return name

    def rename_self(self, token, name):
        actor = self._admin(token)
        uid = str(UUID(str(actor['id'])))
        metadata = dict(actor.get('user_metadata') or {})
        metadata['nombre'] = self._valid_name(name)
        return self._request('PUT',f'/auth/v1/admin/users/{uid}',privileged=True,body={'user_metadata':metadata})

    def delete_user(self, token, uid):
        actor = self._admin(token)
        uid = str(UUID(str(uid)))
        if uid == actor['id']: raise APIError(403)
        # Elimina la cuenta Auth, no las filas del historial DMAIC.
        return self._request('DELETE',f'/auth/v1/admin/users/{uid}',privileged=True,body={'should_soft_delete':False})

    def save_report(self, token, process, report, datos):
        u = self.active_user(token)
        if u['app_metadata']['dmaic_role'] == 'Visitante': raise APIError(403)
        return self._request('POST','/rest/v1/dmaic_historial',token=token,body={'proceso':process,'informe':report,'datos':datos},prefer='return=minimal')

    def reports(self, token):
        self.active_user(token)
        return self._request('GET','/rest/v1/dmaic_historial',token=token,params={'select':'id,creado,usuario_id,proceso,informe','order':'creado.desc','limit':100})

    def report_data(self, token, uid):
        self.active_user(token)
        rows = self._request('GET','/rest/v1/dmaic_historial',token=token,params={'select':'datos','id':'eq.'+str(uid),'limit':1})
        if not rows: raise APIError(404)
        return rows[0]['datos']
