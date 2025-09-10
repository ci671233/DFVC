"""
Phase 4: Model Hub Service - 최종 정리
API 키 필요 없는 로컬 모델 + API 키 필요한 클라우드 모델
"""

import logging
import json
from typing import Dict, List, Any, Optional, Union
from enum import Enum
from dataclasses import dataclass
from sqlalchemy.orm import Session
from datetime import datetime
import os

logger = logging.getLogger(__name__)

class ModelRole(str, Enum):
    PLANNER = "planner"        # 자연어 → Plan JSON 생성
    REFINER = "refiner"        # Plan JSON 검증 및 교정
    SUMMARIZER = "summarizer"  # 결과 설명 및 캡션 생성

class ProviderType(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    COHERE = "cohere"
    OLLAMA = "ollama"          # 로컬 LLM 서빙 (API 키 불필요)
    LOCAL = "local"

@dataclass
class ModelSpec:
    id: str
    name: str
    roles: List[ModelRole]
    provider: ProviderType
    json_strict: bool = False
    context_length: int = 4096
    cost_per_1k: float = 0.0
    description: str = ""
    
@dataclass
class ProviderConfig:
    id: str
    type: ProviderType
    endpoint: Optional[str] = None
    api_key: Optional[str] = None
    models: List[ModelSpec] = None
    enabled: bool = True

class ModelHub:
    """Model Hub - 최종 정리된 모델 관리"""
    
    def __init__(self, db: Session, user_id: str = None):
        logger.info(f"Initializing ModelHub for user: {user_id}")
        self.db = db
        self.user_id = user_id
        self.providers: Dict[str, ProviderConfig] = {}
        self.models: Dict[str, ModelSpec] = {}
        
        # 사용자별 API 키 로드
        self.user_credentials = self._load_user_credentials() if user_id else {}
        
        self.role_descriptions = {
            ModelRole.PLANNER: {
                "title": "Planner (계획 수립)",
                "description": "자연어 질문을 분석하여 Plan JSON을 생성합니다. 데이터 조회, 시각화, 예측 등의 작업을 구조화된 계획으로 변환합니다.",
                "input": "사용자 질문 + 스키마 컨텍스트",
                "output": "Plan JSON (feature, select, from, joins, where 등)",
                "recommended": ["llama3.2:3b", "qwen2.5:3b", "gpt-4o"]
            },
            ModelRole.REFINER: {
                "title": "Refiner (검증 및 교정)",
                "description": "생성된 Plan JSON을 검증하고 오류를 수정합니다. 스키마 규칙, 조인 제약, 데이터 타입 등을 검사합니다.",
                "input": "Plan JSON + 검증 규칙",
                "output": "수정된 Plan JSON + 오류 보고서",
                "recommended": ["llama3.2:3b", "qwen2.5:3b", "claude-3-haiku"]
            },
            ModelRole.SUMMARIZER: {
                "title": "Summarizer (결과 설명)",
                "description": "쿼리 결과를 분석하여 사용자 친화적인 설명과 인사이트를 생성합니다. 차트 캡션, 트렌드 해석 등을 포함합니다.",
                "input": "쿼리 결과 + 메타데이터",
                "output": "자연어 설명 + 인사이트",
                "recommended": ["llama3.2:3b", "qwen2.5:3b", "gpt-4o"]
            }
        }
        
        # 기본 제공자 및 모델 설정
        self._initialize_default_providers()
    
    def _load_user_credentials(self) -> Dict[str, str]:
        """사용자별 API 키를 로드합니다."""
        # 데이터베이스에서 API 키 로드
        return self._load_user_credentials_from_db()
    
    def _initialize_default_providers(self):
        """기본 제공자 및 모델을 초기화합니다."""
        
        # OpenAI 모델들 (API 키 필요)
        openai_models = [
            ModelSpec("gpt-4o", "GPT-4o", [ModelRole.PLANNER, ModelRole.REFINER, ModelRole.SUMMARIZER], 
                     ProviderType.OPENAI, cost_per_1k=0.005, description="최고 성능 모델"),
            ModelSpec("gpt-4o-mini", "GPT-4o Mini", [ModelRole.PLANNER, ModelRole.REFINER, ModelRole.SUMMARIZER], 
                     ProviderType.OPENAI, cost_per_1k=0.00015, description="빠르고 경제적인 모델"),
        ]
        
        # Anthropic 모델들 (API 키 필요)
        anthropic_models = [
            ModelSpec("claude-3-5-sonnet-20241022", "Claude 3.5 Sonnet", [ModelRole.PLANNER, ModelRole.REFINER, ModelRole.SUMMARIZER], 
                     ProviderType.ANTHROPIC, cost_per_1k=0.003, description="최고 성능 Claude 모델"),
            ModelSpec("claude-3-haiku-20240307", "Claude 3 Haiku", [ModelRole.PLANNER, ModelRole.REFINER, ModelRole.SUMMARIZER], 
                     ProviderType.ANTHROPIC, cost_per_1k=0.00025, description="빠르고 경제적인 Claude 모델"),
        ]
        
        # Google 모델들 (API 키 필요)
        google_models = [
            ModelSpec("gemini-1.5-pro", "Gemini 1.5 Pro", [ModelRole.PLANNER, ModelRole.REFINER, ModelRole.SUMMARIZER], 
                     ProviderType.GOOGLE, cost_per_1k=0.00125, description="Google의 최고 성능 모델"),
            ModelSpec("gemini-1.5-flash", "Gemini 1.5 Flash", [ModelRole.PLANNER, ModelRole.REFINER, ModelRole.SUMMARIZER], 
                     ProviderType.GOOGLE, cost_per_1k=0.000075, description="빠르고 경제적인 Google 모델"),
        ]
        
        # Cohere 모델들 (API 키 필요)
        cohere_models = [
            ModelSpec("command-r-plus", "Command R+", [ModelRole.PLANNER, ModelRole.REFINER, ModelRole.SUMMARIZER], 
                     ProviderType.COHERE, cost_per_1k=0.003, description="RAG 최적화, 다국어 지원"),
        ]
        
        # Ollama 모델들 (API 키 불필요 - 로컬 서빙)
        ollama_models = [
            ModelSpec("llama3.2:3b", "Llama 3.2 3B", [ModelRole.PLANNER, ModelRole.REFINER, ModelRole.SUMMARIZER], 
                     ProviderType.OLLAMA, description="경량화된 범용 모델"),
            ModelSpec("qwen2.5:3b", "Qwen 2.5 3B", [ModelRole.PLANNER, ModelRole.REFINER, ModelRole.SUMMARIZER], 
                     ProviderType.OLLAMA, description="다국어 지원 경량 모델"),
        ]
        
        # 제공자 등록 (API 키 불필요한 로컬 모델을 먼저)
        self.providers = {
            # API 키 불필요한 로컬 제공자 (맨 위)
            "ollama": ProviderConfig("ollama", ProviderType.OLLAMA, 
                                   endpoint="http://localhost:11434", models=ollama_models, enabled=True),
            "local": ProviderConfig("local", ProviderType.LOCAL, models=[], enabled=True),
            
            # API 키 필요한 클라우드 제공자들 (아래)
            "openai": ProviderConfig("openai", ProviderType.OPENAI, models=openai_models, 
                                   enabled=bool(self.user_credentials.get("openai") and self.user_credentials.get("openai").strip()),
                                   api_key=self.user_credentials.get("openai")),
            "anthropic": ProviderConfig("anthropic", ProviderType.ANTHROPIC, models=anthropic_models, 
                                      enabled=bool(self.user_credentials.get("anthropic")),
                                      api_key=self.user_credentials.get("anthropic")),
            "google": ProviderConfig("google", ProviderType.GOOGLE, models=google_models, 
                                   enabled=bool(self.user_credentials.get("google")),
                                   api_key=self.user_credentials.get("google")),
            "cohere": ProviderConfig("cohere", ProviderType.COHERE, models=cohere_models, 
                                   enabled=bool(self.user_credentials.get("cohere")),
                                   api_key=self.user_credentials.get("cohere")),
        }
        
        # 모델 인덱스 생성
        
        # 제공자 상태 로그
        for provider_id, provider in self.providers.items():
            logger.info(f"Provider {provider_id}: enabled={provider.enabled}, has_api_key={bool(provider.api_key)}")
        for provider in self.providers.values():
            for model in provider.models or []:
                self.models[model.id] = model
    
    def get_available_models_by_role(self, role: ModelRole) -> List[Dict[str, Any]]:
        """역할별 사용 가능한 모델 목록을 반환합니다."""
        models = []
        for model in self.models.values():
            if role in model.roles:
                provider = self.providers.get(model.provider.value)
                models.append({
                    "id": model.id,
                    "name": model.name,
                    "provider": model.provider.value,
                    "provider_name": provider.id if provider else "Unknown",
                    "description": model.description,
                    "cost_per_1k": model.cost_per_1k,
                    "context_length": model.context_length,
                    "json_strict": model.json_strict,
                    "enabled": provider.enabled if provider else False
                })
        return models
    
    def get_providers(self) -> List[Dict[str, Any]]:
        """사용 가능한 제공자 목록을 반환합니다."""
        providers = []
        for provider in self.providers.values():
            providers.append({
                "id": provider.id,
                "type": provider.type.value,
                "enabled": provider.enabled,
                "endpoint": provider.endpoint,
                "has_api_key": bool(provider.api_key),
                "model_count": len(provider.models) if provider.models else 0
            })
        return providers
    
    def validate_model_profile(self, profile: Dict[str, str]) -> Dict[str, Any]:
        """모델 프로필의 유효성을 검사합니다."""
        result = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        required_roles = [ModelRole.PLANNER, ModelRole.REFINER, ModelRole.SUMMARIZER]
        
        for role in required_roles:
            model_id = profile.get(role.value)
            if not model_id:
                result["errors"].append(f"{role.value} 역할에 모델이 지정되지 않았습니다.")
                result["valid"] = False
                continue
            
            model = self.models.get(model_id)
            if not model:
                result["errors"].append(f"알 수 없는 모델: {model_id}")
                result["valid"] = False
                continue
            
            if role not in model.roles:
                result["errors"].append(f"{model.name}은 {role.value} 역할을 지원하지 않습니다.")
                result["valid"] = False
        
        return result
    
    def get_default_profile(self) -> Dict[str, str]:
        """기본 모델 프로필을 반환합니다 (API 키 불필요한 로컬 모델들)."""
        return {
            "planner": "llama3.2:3b",      # 로컬 모델
            "refiner": "llama3.2:3b",      # 로컬 모델
            "summarizer": "llama3.2:3b"    # 로컬 모델
        }
    
    async def call_model(self, model_id: str, messages: List[Dict], **kwargs) -> Dict[str, Any]:
        """모델을 호출합니다."""
        model = self.models.get(model_id)
        if not model:
            raise ValueError(f"Unknown model: {model_id}")
        
        provider = self.providers.get(model.provider.value)
        if not provider or not provider.enabled:
            raise ValueError(f"Provider {model.provider.value} is not available")
        
        try:
            if model.provider == ProviderType.OPENAI:
                return await self._call_openai(model, messages, **kwargs)
            elif model.provider == ProviderType.ANTHROPIC:
                return await self._call_anthropic(model, messages, **kwargs)
            elif model.provider == ProviderType.GOOGLE:
                return await self._call_google(model, messages, **kwargs)
            elif model.provider == ProviderType.COHERE:
                return await self._call_cohere(model, messages, **kwargs)
            elif model.provider == ProviderType.OLLAMA:
                return await self._call_ollama(model, messages, **kwargs)
            else:
                raise ValueError(f"Unsupported provider: {model.provider}")
                
        except Exception as e:
            logger.error(f"Model call failed for {model_id}: {e}")
            raise
    
    async def _call_openai(self, model: ModelSpec, messages: List[Dict], **kwargs) -> Dict[str, Any]:
        """OpenAI API 호출"""
        try:
            import openai
            client = openai.AsyncOpenAI(api_key=self.user_credentials.get("openai"))
            
            response = await client.chat.completions.create(
                model=model.id,
                messages=messages,
                temperature=kwargs.get('temperature', 0.7),
                max_tokens=kwargs.get('max_tokens', 1000),
            )
            
            return {
                "content": response.choices[0].message.content,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                }
            }
        except Exception as e:
            logger.error(f"OpenAI API call failed: {e}")
            raise
    
    async def _call_anthropic(self, model: ModelSpec, messages: List[Dict], **kwargs) -> Dict[str, Any]:
        """Anthropic API 호출"""
        try:
            import anthropic
            client = anthropic.AsyncAnthropic(api_key=self.user_credentials.get("anthropic"))
            
            # Anthropic은 system 메시지를 별도로 처리
            system_msg = None
            if messages and messages[0]["role"] == "system":
                system_msg = messages[0]["content"]
                messages = messages[1:]
            
            response = await client.messages.create(
                model=model.id,
                system=system_msg,
                messages=messages,
                max_tokens=kwargs.get('max_tokens', 1000),
                temperature=kwargs.get('temperature', 0.7),
            )
            
            return {
                "content": response.content[0].text,
                "usage": {
                    "prompt_tokens": response.usage.input_tokens,
                    "completion_tokens": response.usage.output_tokens,
                    "total_tokens": response.usage.input_tokens + response.usage.output_tokens
                }
            }
        except Exception as e:
            logger.error(f"Anthropic API call failed: {e}")
            raise
    
    async def _call_google(self, model: ModelSpec, messages: List[Dict], **kwargs) -> Dict[str, Any]:
        """Google API 호출"""
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.user_credentials.get("google"))
            
            model_instance = genai.GenerativeModel(model.id)
            response = await model_instance.generate_content_async(
                messages,
                generation_config=genai.types.GenerationConfig(
                    temperature=kwargs.get('temperature', 0.7),
                    max_output_tokens=kwargs.get('max_tokens', 1000),
                )
            )
            
            return {
                "content": response.text,
                "usage": {
                    "prompt_tokens": 0,  # Google은 토큰 사용량을 자세히 제공하지 않음
                    "completion_tokens": 0,
                    "total_tokens": 0
                }
            }
        except Exception as e:
            logger.error(f"Google API call failed: {e}")
            raise
    
    async def _call_cohere(self, model: ModelSpec, messages: List[Dict], **kwargs) -> Dict[str, Any]:
        """Cohere API 호출"""
        try:
            import cohere
            client = cohere.AsyncClient(api_key=self.user_credentials.get("cohere"))
            
            # Cohere는 messages 형식을 다르게 처리
            prompt = "\n".join([f"{msg['role']}: {msg['content']}" for msg in messages])
            
            response = await client.generate(
                model=model.id,
                prompt=prompt,
                max_tokens=kwargs.get('max_tokens', 1000),
                temperature=kwargs.get('temperature', 0.7),
            )
            
            return {
                "content": response.generations[0].text,
                "usage": {
                    "prompt_tokens": 0,  # Cohere는 토큰 사용량을 자세히 제공하지 않음
                    "completion_tokens": 0,
                    "total_tokens": 0
                }
            }
        except Exception as e:
            logger.error(f"Cohere API call failed: {e}")
            raise
    
    async def _call_ollama(self, model: ModelSpec, messages: List[Dict], **kwargs) -> Dict[str, Any]:
        """Ollama API 호출 (API 키 불필요)"""
        try:
            import requests
            
            provider = self.providers.get("ollama")
            endpoint = provider.endpoint if provider else "http://localhost:11434"
            
            # Ollama는 messages를 prompt로 변환해야 함
            prompt = self._convert_messages_to_prompt(messages)
            
            payload = {
                "model": model.id,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": kwargs.get('temperature', 0.7),
                    "num_predict": kwargs.get('max_tokens', 1000)
                }
            }
            
            response = requests.post(f"{endpoint}/api/generate", json=payload, timeout=120)
            response.raise_for_status()
            
            result = response.json()
            
            return {
                "content": result.get("response", ""),
                "usage": {
                    "prompt_tokens": result.get("prompt_eval_count", 0),
                    "completion_tokens": result.get("eval_count", 0),
                    "total_tokens": result.get("prompt_eval_count", 0) + result.get("eval_count", 0)
                }
            }
        except Exception as e:
            logger.error(f"Ollama API call failed: {e}")
            if "Connection" in str(e) or "timeout" in str(e).lower():
                raise Exception(f"Ollama 서버에 연결할 수 없습니다. localhost:11434에서 Ollama가 실행 중인지 확인하세요.")
            raise
    
    def _convert_messages_to_prompt(self, messages: List[Dict]) -> str:
        """OpenAI 형식의 messages를 Ollama prompt로 변환"""
        prompt_parts = []
        
        for message in messages:
            role = message["role"]
            content = message["content"]
            
            if role == "system":
                prompt_parts.append(f"System: {content}")
            elif role == "user":
                prompt_parts.append(f"Human: {content}")
            elif role == "assistant":
                prompt_parts.append(f"Assistant: {content}")
        
        # 마지막에 Assistant: 추가
        prompt_parts.append("Assistant:")
        
        return "\n\n".join(prompt_parts)

    def get_provider_status(self) -> List[Dict[str, Any]]:
        """제공자별 상태를 반환합니다."""
        return self.get_providers()
    
    def get_role_description(self, role: str) -> Dict[str, Any]:
        """역할별 설명을 반환합니다."""
        try:
            role_enum = ModelRole(role)
            return self.role_descriptions.get(role_enum, {})
        except ValueError:
            return {}
    
    def get_models_by_role(self, role: str) -> Dict[str, Any]:
        """역할별 모델 목록을 반환합니다."""
        try:
            role_enum = ModelRole(role)
            models = self.get_available_models_by_role(role_enum)
            description = self.get_role_description(role)
            
            return {
                "role": role,
                "description": description,
                "models": models
            }
        except Exception as e:
            logger.error(f"Get models by role failed: {e}")
            raise
    
    def get_all_roles(self) -> List[Dict[str, Any]]:
        """모든 역할 목록을 반환합니다."""
        roles = []
        for role in ModelRole:
            description = self.get_role_description(role.value)
            models = self.get_available_models_by_role(role)
            
            roles.append({
                "role": role.value,
                "description": description,
                "model_count": len(models)
            })
        
        return roles
    
    def get_model_info(self, model_id: str) -> Dict[str, Any]:
        """특정 모델의 상세 정보를 반환합니다."""
        model = self.models.get(model_id)
        if not model:
            raise ValueError(f"Model not found: {model_id}")
        
        provider = self.providers.get(model.provider.value)
        
        return {
            "id": model.id,
            "name": model.name,
            "provider": model.provider.value,
            "provider_name": provider.id if provider else "Unknown",
            "roles": [role.value for role in model.roles],
            "description": model.description,
            "cost_per_1k": model.cost_per_1k,
            "context_length": model.context_length,
            "json_strict": model.json_strict,
            "enabled": provider.enabled if provider else False
        }
    
    def get_provider_info(self, provider_id: str) -> Dict[str, Any]:
        """특정 제공자의 상세 정보를 반환합니다."""
        provider = self.providers.get(provider_id)
        if not provider:
            raise ValueError(f"Provider not found: {provider_id}")
        
        models = [model for model in self.models.values() if model.provider.value == provider.type.value]
        
        return {
            "id": provider.id,
            "type": provider.type.value,
            "enabled": provider.enabled,
            "endpoint": provider.endpoint,
            "has_api_key": bool(provider.api_key),
            "model_count": len(models),
            "models": [self.get_model_info(model.id) for model in models]
        }
    
    def update_provider_status(self, provider_id: str, enabled: bool) -> bool:
        """제공자의 활성화 상태를 업데이트합니다."""
        provider = self.providers.get(provider_id)
        if not provider:
            return False
        
        provider.enabled = enabled
        return True
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """모델 사용 통계를 반환합니다."""
        # TODO: 실제 사용 통계 구현
        return {
            "total_requests": 0,
            "total_tokens": 0,
            "cost_estimate": 0.0,
            "by_provider": {},
            "by_model": {}
        }
    
    def get_recommended_models(self, role: str) -> List[Dict[str, Any]]:
        """역할별 추천 모델을 반환합니다."""
        try:
            role_enum = ModelRole(role)
            description = self.role_descriptions.get(role_enum, {})
            recommended_ids = description.get("recommended", [])
            
            recommended_models = []
            for model_id in recommended_ids:
                if model_id in self.models:
                    model = self.models[model_id]
                    provider = self.providers.get(model.provider.value)
                    recommended_models.append({
                        "id": model.id,
                        "name": model.name,
                        "provider": model.provider.value,
                        "enabled": provider.enabled if provider else False
                    })
            
            return recommended_models
        except Exception as e:
            logger.error(f"Get recommended models failed: {e}")
            return []
    
    def test_model_connection(self, model_id: str) -> Dict[str, Any]:
        """모델 연결을 테스트합니다."""
        try:
            model = self.models.get(model_id)
            if not model:
                return {"success": False, "error": "Model not found"}
            
            provider = self.providers.get(model.provider.value)
            if not provider or not provider.enabled:
                return {"success": False, "error": "Provider not available"}
            
            # 간단한 테스트 메시지
            test_messages = [{"role": "user", "content": "Hello"}]
            
            # 비동기 호출을 동기적으로 실행
            import asyncio
            result = asyncio.run(self.call_model(model_id, test_messages, max_tokens=10))
            
            return {
                "success": True,
                "response": result.get("content", ""),
                "usage": result.get("usage", {})
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_model_capabilities(self, model_id: str) -> Dict[str, Any]:
        """모델의 기능을 반환합니다."""
        model = self.models.get(model_id)
        if not model:
            return {}
        
        return {
            "supports_json": model.json_strict,
            "context_length": model.context_length,
            "roles": [role.value for role in model.roles],
            "cost_per_1k": model.cost_per_1k,
            "provider": model.provider.value
        }
    
    def search_models(self, query: str) -> List[Dict[str, Any]]:
        """모델을 검색합니다."""
        query_lower = query.lower()
        results = []
        
        for model in self.models.values():
            if (query_lower in model.name.lower() or 
                query_lower in model.description.lower() or
                query_lower in model.provider.value.lower()):
                
                provider = self.providers.get(model.provider.value)
                results.append({
                    "id": model.id,
                    "name": model.name,
                    "provider": model.provider.value,
                    "description": model.description,
                    "enabled": provider.enabled if provider else False
                })
        
        return results

    def save_api_key(self, provider: str, api_key: str) -> bool:
        try:
            # 데이터베이스에 저장
            if self._save_api_key_to_db(provider, api_key):
                # 메모리 상태 업데이트
                if provider in self.providers:
                    self.providers[provider].api_key = api_key
                    self.providers[provider].enabled = bool(api_key and api_key.strip())
                    self.user_credentials[provider] = api_key
                return True
            return False
        except Exception as e:
            logger.error(f"Save API key failed: {e}")
            return False
        try:
            if provider in self.providers:
                self.providers[provider].api_key = api_key
                self.providers[provider].enabled = bool(api_key and api_key.strip())
                # 사용자 자격 증명도 업데이트
                self.user_credentials[provider] = api_key
                return True
            return False
        except Exception as e:
            logger.error(f"Save API key failed: {e}")
            return False
        try:
            if provider in self.providers:
                self.providers[provider].api_key = api_key
                self.providers[provider].enabled = bool(api_key)
                # 사용자 자격 증명도 업데이트
                self.user_credentials[provider] = api_key
                return True
            return False
        except Exception as e:
            logger.error(f"Save API key failed: {e}")
            return False
        """API 키를 저장합니다."""
        try:
            if provider in self.providers:
                self.providers[provider].api_key = api_key
                self.providers[provider].enabled = True
                # 사용자 자격 증명도 업데이트
                self.user_credentials[provider] = api_key
                return True
            return False
        except Exception as e:
            logger.error(f"Save API key failed: {e}")
            return False
    
    def get_api_key(self, provider: str) -> Optional[str]:
        """API 키를 조회합니다."""
        if provider in self.providers:
            return self.providers[provider].api_key
        return None
    
    def delete_api_key(self, provider: str) -> bool:
        try:
            # 데이터베이스에서 삭제
            if self._delete_api_key_from_db(provider):
                # 메모리 상태 업데이트
                if provider in self.providers:
                    self.providers[provider].api_key = None
                    self.providers[provider].enabled = False
                    if provider in self.user_credentials:
                        del self.user_credentials[provider]
                return True
            return False
        except Exception as e:
            logger.error(f"Delete API key failed: {e}")
            return False
        """API 키를 삭제합니다."""
        try:
            if provider in self.providers:
                self.providers[provider].api_key = None
                self.providers[provider].enabled = False
                # 사용자 자격 증명도 업데이트
                if provider in self.user_credentials:
                    del self.user_credentials[provider]
                return True
            return False
        except Exception as e:
            logger.error(f"Delete API key failed: {e}")
            return False

    def _load_user_credentials_from_db(self) -> Dict[str, str]:
        """데이터베이스에서 사용자 API 키를 로드합니다."""
        try:
            from models.database import UserApiKey
            api_keys = self.db.query(UserApiKey).filter(
                UserApiKey.user_id == self.user_id
            ).all()
            
            credentials = {}
            for api_key in api_keys:
                credentials[api_key.provider] = api_key.api_key
            
            return credentials
        except Exception as e:
            logger.error(f"Load API keys from DB failed: {e}")
            return {}
    
    def _save_api_key_to_db(self, provider: str, api_key: str) -> bool:
        """데이터베이스에 API 키를 저장합니다."""
        try:
            from models.database import UserApiKey
            
            # 기존 API 키 조회
            existing = self.db.query(UserApiKey).filter(
                UserApiKey.user_id == self.user_id,
                UserApiKey.provider == provider
            ).first()
            
            if existing:
                # 업데이트
                existing.api_key = api_key
                existing.updated_at = datetime.utcnow()
            else:
                # 새로 생성
                new_key = UserApiKey(
                    user_id=self.user_id,
                    provider=provider,
                    api_key=api_key
                )
                self.db.add(new_key)
            
            self.db.commit()
            return True
        except Exception as e:
            logger.error(f"Save API key to DB failed: {e}")
            self.db.rollback()
            return False
    
    def _delete_api_key_from_db(self, provider: str) -> bool:
        """데이터베이스에서 API 키를 삭제합니다."""
        try:
            from models.database import UserApiKey
            
            existing = self.db.query(UserApiKey).filter(
                UserApiKey.user_id == self.user_id,
                UserApiKey.provider == provider
            ).first()
            
            if existing:
                self.db.delete(existing)
                self.db.commit()
                return True
            return False
        except Exception as e:
            logger.error(f"Delete API key from DB failed: {e}")
            self.db.rollback()
            return False
