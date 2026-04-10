"""
xflow Renamer - Google Drive Service
Integração com Google Drive API para listagem e renomeação de arquivos.
Suporta execução local (OAuth Desktop) e cloud (Streamlit Secrets).
"""

import os
import re
from typing import Optional
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config import DRIVE_SCOPES, VIDEO_EXTENSIONS, IMAGE_EXTENSIONS


def _is_cloud_environment() -> bool:
    """Detecta se está rodando no Streamlit Cloud."""
    try:
        import streamlit as st
        return bool(st.secrets.get("google_oauth", None))
    except Exception:
        return False


class DriveService:
    """Serviço de integração com Google Drive API."""
    
    def __init__(self, credentials_path: str = "credentials.json", token_path: str = "token.json"):
        """
        Inicializa o serviço do Drive.
        
        Args:
            credentials_path: Caminho para o arquivo credentials.json
            token_path: Caminho para o arquivo token.json (persistência)
        """
        self.credentials_path = credentials_path
        self.token_path = token_path
        self.creds: Optional[Credentials] = None
        self.service = None
    
    def authenticate(self) -> bool:
        """
        Realiza autenticação OAuth2 com o Google Drive.
        Usa Streamlit Secrets no cloud, ou fluxo Desktop local.
        
        Returns:
            True se autenticação bem sucedida
        """
        if _is_cloud_environment():
            return self._authenticate_cloud()
        else:
            return self._authenticate_local()
    
    def _authenticate_cloud(self) -> bool:
        """Autenticação via Streamlit Secrets (cloud deployment)."""
        import streamlit as st
        
        oauth = st.secrets["google_oauth"]
        
        self.creds = Credentials(
            token=None,
            refresh_token=oauth["refresh_token"],
            token_uri=oauth["token_uri"],
            client_id=oauth["client_id"],
            client_secret=oauth["client_secret"],
            scopes=DRIVE_SCOPES
        )
        
        # Força refresh para obter access token válido
        self.creds.refresh(Request())
        
        self.service = build('drive', 'v3', credentials=self.creds)
        return True
    
    def _authenticate_local(self) -> bool:
        """Autenticação via OAuth Desktop (execução local)."""
        # Verifica se já existe token salvo
        if os.path.exists(self.token_path):
            self.creds = Credentials.from_authorized_user_file(self.token_path, DRIVE_SCOPES)
        
        # Se não há credenciais válidas, faz o fluxo de autenticação
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                try:
                    self.creds.refresh(Request())
                except Exception:
                    # Token expirado, precisa reautenticar
                    self.creds = None
            
            if not self.creds:
                if not os.path.exists(self.credentials_path):
                    raise FileNotFoundError(
                        f"Arquivo '{self.credentials_path}' não encontrado. "
                        "Baixe as credenciais do Google Cloud Console."
                    )
                
                from google_auth_oauthlib.flow import InstalledAppFlow
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, DRIVE_SCOPES
                )
                self.creds = flow.run_local_server(port=0)
            
            # Salva o token para próximas execuções
            with open(self.token_path, 'w') as token:
                token.write(self.creds.to_json())
        
        # Inicializa o serviço
        self.service = build('drive', 'v3', credentials=self.creds)
        return True
    
    def is_authenticated(self) -> bool:
        """Verifica se está autenticado."""
        return self.service is not None
    
    def extract_folder_id(self, folder_url: str) -> Optional[str]:
        """
        Extrai o ID da pasta a partir do link do Google Drive.
        
        Args:
            folder_url: URL completa da pasta do Drive
        
        Returns:
            ID da pasta ou None se não encontrado
        """
        patterns = [
            r'folders/([a-zA-Z0-9_-]+)',  # /folders/ID
            r'id=([a-zA-Z0-9_-]+)',        # ?id=ID
            r'/d/([a-zA-Z0-9_-]+)',         # /d/ID/
        ]
        
        for pattern in patterns:
            match = re.search(pattern, folder_url)
            if match:
                return match.group(1)
        
        # Se não é URL, assume que é o próprio ID
        if re.match(r'^[a-zA-Z0-9_-]+$', folder_url):
            return folder_url
        
        return None
    
    def list_video_files(self, folder_id: str) -> list[dict]:
        """
        Lista arquivos de vídeo em uma pasta do Drive.
        
        Args:
            folder_id: ID da pasta
        
        Returns:
            Lista de arquivos com id, name, mimeType, detected_format
        """
        if not self.service:
            raise RuntimeError("Serviço não autenticado. Execute authenticate() primeiro.")
        
        try:
            # Query para buscar arquivos na pasta
            query = f"'{folder_id}' in parents and trashed = false"
            
            results = self.service.files().list(
                q=query,
                pageSize=100,
                fields="nextPageToken, files(id, name, mimeType, size, videoMediaMetadata, imageMediaMetadata)",
                includeItemsFromAllDrives=True,
                supportsAllDrives=True
            ).execute()
            
            files = results.get('files', [])
            
            # Filtra apenas arquivos de vídeo e imagem
            media_files = []
            for file in files:
                name_lower = file['name'].lower()
                is_video = any(name_lower.endswith(ext) for ext in VIDEO_EXTENSIONS)
                is_image = any(name_lower.endswith(ext) for ext in IMAGE_EXTENSIONS)
                
                if is_video or is_image:
                    file['is_video'] = is_video
                    file['is_image'] = is_image
                    
                    # Auto-detect format from dimensions
                    file['detected_format'] = self._detect_format(file)
                    
                    media_files.append(file)
            
            return media_files
            
        except HttpError as error:
            raise RuntimeError(f"Erro ao listar arquivos: {error}")
    
    @staticmethod
    def _detect_format(file: dict) -> str:
        """
        Detecta formato (FD/ST) baseado no aspect ratio.
        
        Estratégias de detecção (em ordem de prioridade):
        1. videoMediaMetadata (API do Drive)
        2. imageMediaMetadata (API do Drive)
        3. Dimensões no nome do arquivo (ex: 1080x1920, 1080x1350)
        
        9:16 (vertical alto) → ST (Stories)
        4:5 (vertical leve)  → FD (Feed)
        1:1 (quadrado)       → FD (Feed)
        16:9 (horizontal)    → FD (Feed)
        """
        width, height = 0, 0
        
        # Estratégia 1: videoMediaMetadata
        meta = file.get('videoMediaMetadata', {})
        if meta:
            width = meta.get('width', 0)
            height = meta.get('height', 0)
        
        # Estratégia 2: imageMediaMetadata
        if not width or not height:
            meta = file.get('imageMediaMetadata', {})
            if meta:
                width = meta.get('width', 0)
                height = meta.get('height', 0)
        
        # Estratégia 3: Extrair dimensões do nome do arquivo
        if not width or not height:
            name = file.get('name', '')
            # Procura padrões como "1080x1920", "1080x1350"
            dim_match = re.search(r'(\d{3,4})\s*x\s*(\d{3,4})', name, re.IGNORECASE)
            if dim_match:
                width = int(dim_match.group(1))
                height = int(dim_match.group(2))
        
        if not width or not height:
            return '—'
        
        ratio = width / height
        
        if ratio <= 0.65:     # 9:16 = 0.5625 → Stories
            return 'ST'
        else:                 # 4:5 = 0.8, 1:1 = 1.0, 16:9 = 1.78 → Feed
            return 'FD'
    
    def rename_file(self, file_id: str, new_name: str) -> dict:
        """
        Renomeia um arquivo no Drive.
        
        Args:
            file_id: ID do arquivo
            new_name: Novo nome do arquivo
        
        Returns:
            Dados do arquivo atualizado
        """
        if not self.service:
            raise RuntimeError("Serviço não autenticado.")
        
        try:
            file_metadata = {'name': new_name}
            updated_file = self.service.files().update(
                fileId=file_id,
                body=file_metadata,
                fields='id, name',
                supportsAllDrives=True
            ).execute()
            
            return updated_file
            
        except HttpError as error:
            raise RuntimeError(f"Erro ao renomear arquivo: {error}")
    
    def batch_rename(self, rename_list: list[dict], progress_callback=None) -> dict:
        """
        Renomeia múltiplos arquivos em lote.
        
        Args:
            rename_list: Lista de dicts com 'id' e 'new_name'
            progress_callback: Função opcional para reportar progresso (current, total)
        
        Returns:
            Dict com 'success', 'failed', 'errors'
        """
        results = {
            'success': [],
            'failed': [],
            'errors': []
        }
        
        total = len(rename_list)
        
        for i, item in enumerate(rename_list):
            try:
                updated = self.rename_file(item['id'], item['new_name'])
                results['success'].append({
                    'original': item.get('original_name', ''),
                    'new': updated['name']
                })
            except Exception as e:
                results['failed'].append(item.get('original_name', item['id']))
                results['errors'].append(str(e))
            
            if progress_callback:
                progress_callback(i + 1, total)
        
        return results
    
    def get_folder_info(self, folder_id: str) -> Optional[dict]:
        """
        Obtém informações sobre uma pasta.
        
        Args:
            folder_id: ID da pasta
        
        Returns:
            Dict com informações da pasta ou None
        """
        if not self.service:
            return None
        
        try:
            folder = self.service.files().get(
                fileId=folder_id,
                fields='id, name, mimeType',
                supportsAllDrives=True
            ).execute()
            return folder
        except HttpError:
            return None
