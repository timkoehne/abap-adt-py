from datetime import datetime

import requests
from requests.auth import HTTPBasicAuth

from .compat_typing import Any, Literal, List, Dict, Optional, Sequence, Tuple, Union
from .api.syntax import SyntaxCheckResult, syntax_check
from .api.navigation import (
    CompletionProposal,
    SourceLocation,
    Usage,
    code_completion,
    find_definition,
    where_used,
)
from .api.objectstructure import object_structure
from .api.prettyprint import (
    PrettyPrintSettings,
    prettyprint,
    set_pretty_printer_settings,
)
from .api.create import (
    PackageTypes,
    ServiceBindingCategories,
    create,
    create_package,
    create_service_binding,
    create_table_type,
    create_test_class_include,
)
from .api.ddic import (
    DataElement,
    Domain,
    FieldLabels,
    FixedValue,
    ReferenceKinds,
    create_data_element,
    create_domain,
    get_data_element,
    get_domain,
    update_data_element,
    update_domain,
)
from .api.messageclass import (
    Message,
    MessageClass,
    create_message_class,
    delete_messages,
    get_message_class,
    set_messages,
)
from .api.authorization import (
    AuthorizationField,
    AuthorizationObject,
    create_authorization_field,
    create_authorization_object,
    get_authorization_field,
    get_authorization_object,
    update_authorization_field,
    update_authorization_object,
)
from .api.enhancements import (
    BadiDefinition,
    BadiImplementation,
    EnhancementImplementation,
    EnhancementSpot,
    create_enhancement_implementation,
    create_enhancement_spot,
    get_enhancement_implementation,
    get_enhancement_spot,
    update_enhancement_implementation,
)
from .api.servicebinding import (
    ServiceBinding,
    get_service_binding,
    publish_service_binding,
    unpublish_service_binding,
)
from .api.numberrange import Buffering, create_number_range_object
from .api.languageversion import LanguageVersion, get_language_version, set_language_version
from .api.apirelease import ApiReleaseState, get_api_release_state
from .api.lockobject import LockObject, LockTable, create_lock_object, get_lock_object
from .api.applicationjob import (
    ApplicationLogObject,
    JobCatalogEntry,
    JobTemplate,
    LogSubobject,
    ParameterValue,
    create_application_log_object,
    create_job_catalog_entry,
    create_job_template,
    get_application_log_object,
    get_job_catalog_entry,
    get_job_template,
)
from .api.checkvariant import (
    AtcCheck,
    AtcCheckDetails,
    CheckVariant,
    delete_check_variant,
    get_atc_check,
    get_check_variant,
    list_atc_checks,
    save_check_variant,
)
from .api.activate import InactiveObject, activate, activate_objects, inactive_objects
from .api.create import ObjectTypes
from .api.delete import delete, delete_objects
from .api.dumps import Dump, DumpSummary, get_dump, list_dumps
from .api.lock import lock, unlock
from .api.login import login
from .api.atc import (
    AtcResult,
    AtcVariant,
    atc_documentation,
    default_check_variant,
    list_check_variants,
    run_atc,
)
from .api.classrun import run_class
from .api.content import get_object_source, set_object_source
from .api.datapreview import QueryResult, run_query
from .api.search import search_object
from .api.transport import (
    TransportInfo,
    TransportRequest,
    create_transport,
    delete_transport,
    list_transports,
    release_transport,
    transport_info,
)
from .api.repository import (
    NodeStructure,
    PackageInfo,
    RepositoryNode,
    node_contents,
    object_package_path,
    package_contents,
)
from .api.unittest import UnitTestAlert, UnittestFlags, run_unit_test
from .http_request import HttpRequestParameters


class AdtClient:
    sap_host: str
    csrf_token: str = "fetch"
    request_number: int = 0
    statefulness: Literal["stateless", "stateful"] = "stateless"

    def __init__(
        self,
        sap_host: str,
        username: str,
        password: str,
        client: str,
        language: str,
        reconnect: bool = True,
    ):
        """reconnect: log in again and retry once when the session has expired.

        This only happens while no object is locked. Locks belong to the session,
        so an expired session while holding a lock raises SessionError instead.
        """
        self.username = username
        self.reconnect = reconnect
        self.session = requests.Session()
        self.session.auth = HTTPBasicAuth(username, password)
        # merged into the query string of every request made with this session
        self.session.params = {"sap-client": client, "sap-language": language}
        self.sap_host = sap_host
        self.client = client
        self.language = language

    def build_request_parameters(self) -> HttpRequestParameters:
        http_request_parameters: HttpRequestParameters = {
            "host": self.sap_host,
            "csrf_token": self.csrf_token,
            "statefulness": self.statefulness,
            "request_number": self.request_number,
            "session": self.session,
        }
        # a new session can't continue the locks of the old one
        if self.reconnect and self.statefulness == "stateless":
            http_request_parameters["refresh_csrf_token"] = self._refresh_csrf_token
        self.request_number += 1
        return http_request_parameters

    def _refresh_csrf_token(self) -> str:
        self.login()
        return self.csrf_token

    def login(self) -> bool:
        http_request_parameters = self.build_request_parameters()
        self.csrf_token = login(http_request_parameters)
        return True

    def search_object(self, query: str, max_results: int = 1) -> List[Dict[str, str]]:
        http_request_parameters = self.build_request_parameters()
        elements = search_object(http_request_parameters, query, max_results)
        return elements

    def get_object_source(
        self, object_uri: str, version: Literal["active", "inactive"] = "active"
    ) -> str:
        http_request_parameters = self.build_request_parameters()
        response = get_object_source(http_request_parameters, object_uri, version)
        return response

    def activate(self, object_name: str, object_uri: str) -> bool:
        """Raises ActivationError if the object is still inactive afterwards."""
        http_request_parameters = self.build_request_parameters()
        response = activate(http_request_parameters, object_name, object_uri)
        return response

    def activate_objects(self, objects: Sequence[Tuple[str, str]]) -> bool:
        """Activate several objects together, as (name, uri) pairs.

        Needed for objects that depend on each other, e.g. a CDS root view with a
        composition and its child. Raises ActivationError if any is still inactive.
        """
        http_request_parameters = self.build_request_parameters()
        response = activate_objects(http_request_parameters, objects)
        return response

    def inactive_objects(self) -> List[InactiveObject]:
        http_request_parameters = self.build_request_parameters()
        response = inactive_objects(http_request_parameters)
        return response

    def lock(self, object_uri: str) -> str:
        # built before switching to stateful, so an expired session can still reconnect
        http_request_parameters = self.build_request_parameters()
        http_request_parameters["statefulness"] = "stateful"
        response = lock(http_request_parameters, object_uri)
        # only a granted lock makes the client stateful: after a failed lock nobody unlocks, and a client left
        # stateful sends every later request stateful (SAP then pairs the nodestructure descriptions wrongly)
        self.statefulness = "stateful"
        return response

    def unlock(self, object_uri: str, lock_handle: str) -> bool:
        http_request_parameters = self.build_request_parameters()
        try:
            return unlock(http_request_parameters, object_uri, lock_handle)
        finally:
            self.statefulness = "stateless"

    def set_object_source(
        self,
        object_uri: str,
        source_code: str,
        lock_handle: str,
        transport: Optional[str] = None,
    ) -> bool:
        http_request_parameters = self.build_request_parameters()
        response = set_object_source(
            http_request_parameters, object_uri, source_code, lock_handle, transport
        )
        return response

    def run_unit_test(
        self, object_uri: str, unit_test_flags: UnittestFlags = UnittestFlags()
    ) -> List[UnitTestAlert]:
        http_request_parameters = self.build_request_parameters()
        response = run_unit_test(http_request_parameters, object_uri, unit_test_flags)
        return response

    def delete(
        self, object_uri: str, lock_handle: str, transport: Optional[str] = None
    ) -> bool:
        http_request_parameters = self.build_request_parameters()
        response = delete(http_request_parameters, object_uri, lock_handle, transport)
        return response

    def delete_objects(
        self, object_uris: Sequence[str], transport: Optional[str] = None
    ) -> bool:
        """Delete several objects together, without locking them.

        Needed for objects that use each other, e.g. a CDS root view and its child.
        Raises AdtError if any object wasn't deleted.
        """
        http_request_parameters = self.build_request_parameters()
        response = delete_objects(http_request_parameters, object_uris, transport)
        return response

    def create(
        self,
        object_type: ObjectTypes,
        name: str,
        parent: str,
        description: str,
        transport: Optional[str] = None,
        language_version: Optional[str] = None,
    ) -> bool:
        """language_version: standard (default), cloudDevelopment or keyUser (also X, 5, 2).

        An object SAP refuses the version for, e.g. a report in cloudDevelopment, is deleted again.
        """
        http_request_parameters = self.build_request_parameters()
        response = create(
            http_request_parameters,
            object_type,
            name,
            parent,
            description,
            self.username,
            transport,
            language_version,
        )
        return response

    def get_language_version(self, object_uri: str) -> LanguageVersion:
        """The object's ABAP language version (standard, cloudDevelopment, keyUser) and the versions it may have.

        version is "" for objects without one, e.g. message classes and includes.
        """
        http_request_parameters = self.build_request_parameters()
        response = get_language_version(http_request_parameters, object_uri)
        return response

    def get_api_release_state(self, object_uri: str) -> ApiReleaseState:
        """Release state of an API, e.g. /sap/bc/adt/ddic/tables/tcurx: its contracts (C1 = use in cloud
        development and key user apps), whether it can be used in ABAP for Cloud Development, and the
        successors SAP names for it.

        SAP answers the same for an object that doesn't exist as for one that is not released.
        """
        http_request_parameters = self.build_request_parameters()
        response = get_api_release_state(http_request_parameters, object_uri)
        return response

    def set_language_version(
        self,
        object_uri: str,
        version: str,
        transport: Optional[str] = None,
        activate: bool = True,
    ) -> bool:
        """Change an object's ABAP language version (standard, cloudDevelopment, keyUser) and activate it.

        Raises ActivationError if its code is not valid in the new version; the active version stays as it was.
        """
        http_request_parameters = self.build_request_parameters()
        response = set_language_version(
            http_request_parameters, object_uri, version, transport, activate
        )
        return response

    def create_package(
        self,
        name: str,
        description: str,
        parent: str = "",
        package_type: PackageTypes = "development",
        software_component: Optional[str] = None,
        transport_layer: str = "",
        transport: Optional[str] = None,
        record_changes: Optional[bool] = None,
    ) -> bool:
        http_request_parameters = self.build_request_parameters()
        response = create_package(
            http_request_parameters,
            name,
            description,
            self.username,
            parent,
            package_type,
            software_component,
            transport_layer,
            transport,
            record_changes,
        )
        return response

    def create_test_class_include(
        self, class_name: str, lock_handle: str, transport: Optional[str] = None
    ) -> bool:
        http_request_parameters = self.build_request_parameters()
        response = create_test_class_include(
            http_request_parameters, class_name, lock_handle, transport
        )
        return response

    def prettyprint(self, src: str) -> str:
        http_request_parameters = self.build_request_parameters()
        response = prettyprint(http_request_parameters, src)
        return response

    def prettyprint_settings(self, settings: PrettyPrintSettings) -> bool:
        http_request_parameters = self.build_request_parameters()
        response = set_pretty_printer_settings(http_request_parameters, settings)
        return response

    def syntax_check(
        self,
        object_uri: str,
        include_uri: str,
        src: str,
        version: Literal["active", "inactive"] = "active",
    ) -> List[SyntaxCheckResult]:
        http_request_parameters = self.build_request_parameters()
        response = syntax_check(
            http_request_parameters, object_uri, include_uri, src, version
        )
        return response

    def object_structure(self, object_uri: str):
        http_request_parameters = self.build_request_parameters()
        response = object_structure(http_request_parameters, object_uri)
        return response

    def node_contents(
        self, parent_type: str, parent_name: str, node_key: Optional[str] = None
    ) -> NodeStructure:
        http_request_parameters = self.build_request_parameters()
        response = node_contents(
            http_request_parameters, parent_type, parent_name, node_key
        )
        return response

    def package_contents(
        self, package: str, recursive: bool = False
    ) -> List[RepositoryNode]:
        http_request_parameters = self.build_request_parameters()
        response = package_contents(http_request_parameters, package, recursive)
        return response

    def object_package_path(self, object_uri: str) -> List[PackageInfo]:
        http_request_parameters = self.build_request_parameters()
        response = object_package_path(http_request_parameters, object_uri)
        return response

    def transport_info(
        self, object_uri: str, package: str = "", operation: str = "I"
    ) -> TransportInfo:
        http_request_parameters = self.build_request_parameters()
        response = transport_info(
            http_request_parameters, object_uri, package, operation
        )
        return response

    def create_transport(self, object_uri: str, description: str, package: str) -> str:
        http_request_parameters = self.build_request_parameters()
        response = create_transport(
            http_request_parameters, object_uri, description, package
        )
        return response

    def list_transports(self, user: Optional[str] = None) -> List[TransportRequest]:
        http_request_parameters = self.build_request_parameters()
        response = list_transports(http_request_parameters, user or self.username)
        return response

    def release_transport(self, transport: str) -> bool:
        http_request_parameters = self.build_request_parameters()
        response = release_transport(http_request_parameters, transport)
        return response

    def delete_transport(self, transport: str) -> bool:
        http_request_parameters = self.build_request_parameters()
        response = delete_transport(http_request_parameters, transport)
        return response

    def run_query(self, query: str, max_rows: int = 100) -> QueryResult:
        http_request_parameters = self.build_request_parameters()
        response = run_query(http_request_parameters, query, max_rows)
        return response

    def run_class(self, class_name: str) -> str:
        http_request_parameters = self.build_request_parameters()
        response = run_class(http_request_parameters, class_name)
        return response

    def run_atc(
        self,
        object_uris: Union[str, List[str]],
        check_variant: Optional[str] = None,
        max_findings: int = 100,
    ) -> AtcResult:
        http_request_parameters = self.build_request_parameters()
        response = run_atc(
            http_request_parameters, object_uris, check_variant, max_findings
        )
        return response

    def default_check_variant(self) -> str:
        http_request_parameters = self.build_request_parameters()
        response = default_check_variant(http_request_parameters)
        return response

    def list_check_variants(
        self, pattern: str = "*", max_results: int = 100
    ) -> List[AtcVariant]:
        http_request_parameters = self.build_request_parameters()
        response = list_check_variants(http_request_parameters, pattern, max_results)
        return response

    def list_atc_checks(self) -> List[AtcCheck]:
        """The checks a check variant can contain, with their categories."""
        http_request_parameters = self.build_request_parameters()
        response = list_atc_checks(http_request_parameters)
        return response

    def get_atc_check(self, check: str) -> AtcCheckDetails:
        """A check's description, category and parameters with their descriptions and default values."""
        http_request_parameters = self.build_request_parameters()
        response = get_atc_check(http_request_parameters, check)
        return response

    def get_check_variant(self, name: str) -> CheckVariant:
        """A check variant (object kind CHKV) with its checks and their parameter values.

        Old Code Inspector variants such as DEFAULT are not CHKV objects (NotFoundError).
        """
        http_request_parameters = self.build_request_parameters()
        response = get_check_variant(http_request_parameters, name)
        return response

    def save_check_variant(
        self,
        name: str,
        package: str,
        description: str,
        checks: List[Dict[str, Any]],
        transport: Optional[str] = None,
        activate: bool = True,
    ) -> bool:
        """Create a check variant, or overwrite it, with these checks and activate it.

        checks: [{"name": "CI_SYSUBRC", "parameters": {"ReadDB": True}}, {"name": "CI_NO_ORDER_BY"}];
        parameters left out keep the check's defaults (see get_atc_check). Raises ActivationError if a check
        refuses its parameters. Its uri is /sap/bc/adt/atc/checkvariants/<name in lower case>.
        """
        http_request_parameters = self.build_request_parameters()
        response = save_check_variant(
            http_request_parameters,
            name,
            package,
            description,
            self.username,
            checks,
            self.language,
            transport,
            activate,
        )
        return response

    def delete_check_variant(self, name: str, transport: Optional[str] = None) -> bool:
        http_request_parameters = self.build_request_parameters()
        response = delete_check_variant(http_request_parameters, name, transport)
        return response

    def atc_documentation(self, documentation_uri: str, as_html: bool = False) -> str:
        http_request_parameters = self.build_request_parameters()
        response = atc_documentation(
            http_request_parameters, documentation_uri, as_html
        )
        return response

    def find_definition(
        self, source_uri: str, source: str, line: int, column: int
    ) -> Optional[SourceLocation]:
        http_request_parameters = self.build_request_parameters()
        response = find_definition(
            http_request_parameters, source_uri, source, line, column
        )
        return response

    def where_used(
        self,
        object_uri: str,
        line: Optional[int] = None,
        column: Optional[int] = None,
    ) -> List[Usage]:
        http_request_parameters = self.build_request_parameters()
        response = where_used(http_request_parameters, object_uri, line, column)
        return response

    def code_completion(
        self, source_uri: str, source: str, line: int, column: int
    ) -> List[CompletionProposal]:
        http_request_parameters = self.build_request_parameters()
        response = code_completion(
            http_request_parameters, source_uri, source, line, column
        )
        return response

    def list_dumps(
        self,
        user: Optional[str] = None,
        runtime_error: Optional[str] = None,
        since: Optional[datetime] = None,
        max_results: int = 50,
    ) -> List[DumpSummary]:
        http_request_parameters = self.build_request_parameters()
        response = list_dumps(
            http_request_parameters, user, runtime_error, since, max_results
        )
        return response

    def get_dump(self, dump_id: str) -> Dump:
        http_request_parameters = self.build_request_parameters()
        response = get_dump(http_request_parameters, dump_id)
        return response

    def create_domain(
        self,
        name: str,
        package: str,
        description: str,
        data_type: str,
        length: int,
        decimals: int = 0,
        transport: Optional[str] = None,
        output_length: int = 0,
        conversion_exit: str = "",
        sign: bool = False,
        lowercase: bool = False,
        value_table: str = "",
        fixed_values: Optional[List[FixedValue]] = None,
        activate: bool = True,
    ) -> bool:
        """Create a domain and activate it.

        output_length 0 lets SAP calculate it. fixed_values are single values
        ({"low": "N", "text": "New"}) or intervals ({"low": "1", "high": "9", "text": ...}).
        """
        http_request_parameters = self.build_request_parameters()
        response = create_domain(
            http_request_parameters,
            name,
            package,
            description,
            self.username,
            data_type,
            length,
            decimals,
            self.language,
            transport,
            output_length,
            conversion_exit,
            sign,
            lowercase,
            value_table,
            fixed_values,
            activate,
        )
        return response

    def get_domain(
        self, name: str, version: Optional[Literal["active", "inactive"]] = None
    ) -> Domain:
        http_request_parameters = self.build_request_parameters()
        response = get_domain(http_request_parameters, name, version)
        return response

    def update_domain(
        self,
        name: str,
        description: Optional[str] = None,
        data_type: Optional[str] = None,
        length: Optional[int] = None,
        decimals: Optional[int] = None,
        output_length: Optional[int] = None,
        conversion_exit: Optional[str] = None,
        sign: Optional[bool] = None,
        lowercase: Optional[bool] = None,
        value_table: Optional[str] = None,
        fixed_values: Optional[List[FixedValue]] = None,
        transport: Optional[str] = None,
        activate: bool = True,
    ) -> bool:
        """Change a domain and activate it. Arguments left at None keep their value.

        fixed_values replaces all fixed values, [] removes them.
        """
        http_request_parameters = self.build_request_parameters()
        response = update_domain(
            http_request_parameters,
            name,
            self.username,
            self.language,
            transport,
            activate,
            description=description,
            data_type=data_type,
            length=length,
            decimals=decimals,
            output_length=output_length,
            conversion_exit=conversion_exit,
            sign=sign,
            lowercase=lowercase,
            value_table=value_table,
            fixed_values=fixed_values,
        )
        return response

    def create_data_element(
        self,
        name: str,
        package: str,
        description: str,
        domain: Optional[str] = None,
        data_type: Optional[str] = None,
        length: int = 0,
        decimals: int = 0,
        reference_to: Optional[str] = None,
        reference_kind: ReferenceKinds = "class",
        labels: Optional[FieldLabels] = None,
        label_lengths: Optional[Dict[str, int]] = None,
        search_help: str = "",
        search_help_parameter: str = "",
        parameter_id: str = "",
        default_component_name: str = "",
        change_document: bool = False,
        transport: Optional[str] = None,
        activate: bool = True,
    ) -> bool:
        """Create a data element and activate it.

        Typed by a domain (domain="ZSTATUS"), a built-in type (data_type="CHAR",
        length=10) or as a reference: TYPE REF TO a class or interface
        (reference_to="ZCL_FOO"), a dictionary type (reference_kind="dictionary") or a
        built-in type (reference_to="STRING", reference_kind="built_in").
        labels: {"short": ..., "medium": ..., "long": ..., "heading": ...} with at most
        10, 20, 40 and 55 characters.
        """
        http_request_parameters = self.build_request_parameters()
        response = create_data_element(
            http_request_parameters,
            name,
            package,
            description,
            self.username,
            domain=domain,
            data_type=data_type,
            length=length,
            decimals=decimals,
            reference_to=reference_to,
            reference_kind=reference_kind,
            labels=labels,
            label_lengths=label_lengths,
            search_help=search_help,
            search_help_parameter=search_help_parameter,
            parameter_id=parameter_id,
            default_component_name=default_component_name,
            change_document=change_document,
            language=self.language,
            transport=transport,
            activate=activate,
        )
        return response

    def get_data_element(
        self, name: str, version: Optional[Literal["active", "inactive"]] = None
    ) -> DataElement:
        http_request_parameters = self.build_request_parameters()
        response = get_data_element(http_request_parameters, name, version)
        return response

    def update_data_element(
        self,
        name: str,
        description: Optional[str] = None,
        domain: Optional[str] = None,
        data_type: Optional[str] = None,
        length: Optional[int] = None,
        decimals: Optional[int] = None,
        reference_to: Optional[str] = None,
        reference_kind: ReferenceKinds = "class",
        labels: Optional[FieldLabels] = None,
        label_lengths: Optional[Dict[str, int]] = None,
        search_help: Optional[str] = None,
        search_help_parameter: Optional[str] = None,
        parameter_id: Optional[str] = None,
        default_component_name: Optional[str] = None,
        change_document: Optional[bool] = None,
        transport: Optional[str] = None,
        activate: bool = True,
    ) -> bool:
        """Change a data element and activate it. Arguments left at None keep their value.

        Passing domain, data_type or reference_to changes the type; labels only
        changes the labels it contains.
        """
        http_request_parameters = self.build_request_parameters()
        response = update_data_element(
            http_request_parameters,
            name,
            self.username,
            self.language,
            transport,
            activate,
            description=description,
            domain=domain,
            data_type=data_type,
            length=length,
            decimals=decimals,
            reference_to=reference_to,
            reference_kind=reference_kind,
            labels=labels,
            label_lengths=label_lengths,
            search_help=search_help,
            search_help_parameter=search_help_parameter,
            parameter_id=parameter_id,
            default_component_name=default_component_name,
            change_document=change_document,
        )
        return response

    def create_message_class(
        self,
        name: str,
        package: str,
        description: str,
        messages: Optional[List[Message]] = None,
        transport: Optional[str] = None,
    ) -> bool:
        """Create a message class, optionally with messages (see set_messages)."""
        http_request_parameters = self.build_request_parameters()
        response = create_message_class(
            http_request_parameters,
            name,
            package,
            description,
            self.username,
            messages,
            self.language,
            transport,
        )
        return response

    def get_message_class(self, name: str) -> MessageClass:
        http_request_parameters = self.build_request_parameters()
        response = get_message_class(http_request_parameters, name)
        return response

    def get_messages(self, message_class: str) -> List[Message]:
        return self.get_message_class(message_class)["messages"]

    def set_messages(
        self,
        message_class: str,
        messages: List[Message],
        transport: Optional[str] = None,
        delete_others: bool = False,
    ) -> bool:
        """Add or change messages, e.g. [{"number": "001", "text": "Bin &1 is blocked"}].

        A message can also set "self_explanatory": False. Messages not in the list
        are kept, unless delete_others is True.
        """
        http_request_parameters = self.build_request_parameters()
        response = set_messages(
            http_request_parameters,
            message_class,
            messages,
            self.username,
            self.language,
            transport,
            delete_others,
        )
        return response

    def delete_messages(
        self, message_class: str, numbers: List[str], transport: Optional[str] = None
    ) -> bool:
        http_request_parameters = self.build_request_parameters()
        response = delete_messages(
            http_request_parameters,
            message_class,
            numbers,
            self.username,
            self.language,
            transport,
        )
        return response

    def create_authorization_object(
        self,
        name: str,
        package: str,
        description: str,
        object_class: str,
        fields: List[str],
        activities: Optional[List[str]] = None,
        transport: Optional[str] = None,
    ) -> bool:
        """Create an authorization object, e.g. object_class="AAAB",
        fields=["BUKRS", "ACTVT"], activities=["02", "03"] (the allowed ACTVT values).

        Its uri is /sap/bc/adt/aps/iam/suso/<name in lower case>, e.g. for delete.
        """
        http_request_parameters = self.build_request_parameters()
        response = create_authorization_object(
            http_request_parameters,
            name,
            package,
            description,
            self.username,
            object_class,
            fields,
            activities,
            self.language,
            transport,
        )
        return response

    def get_authorization_object(self, name: str) -> AuthorizationObject:
        http_request_parameters = self.build_request_parameters()
        response = get_authorization_object(http_request_parameters, name)
        return response

    def update_authorization_object(
        self,
        name: str,
        description: Optional[str] = None,
        object_class: Optional[str] = None,
        fields: Optional[List[str]] = None,
        activities: Optional[List[str]] = None,
        transport: Optional[str] = None,
    ) -> bool:
        """Change an authorization object. Arguments left at None keep their value."""
        http_request_parameters = self.build_request_parameters()
        response = update_authorization_object(
            http_request_parameters,
            name,
            self.username,
            self.language,
            transport,
            description,
            object_class,
            fields,
            activities,
        )
        return response

    def create_authorization_field(
        self,
        name: str,
        package: str,
        data_element: str,
        check_table: str = "",
        transport: Optional[str] = None,
    ) -> bool:
        """Create an authorization field typed by an existing data element, e.g.
        data_element="S_CARR_ID", check_table="SCARR".

        The field is active right away and takes its description from the data element.
        Its uri is /sap/bc/adt/aps/iam/auth/<name in lower case>, e.g. for delete.
        A field can only be deleted when no authorization object uses it anymore.
        """
        http_request_parameters = self.build_request_parameters()
        response = create_authorization_field(
            http_request_parameters,
            name,
            package,
            self.username,
            data_element,
            check_table,
            self.language,
            transport,
        )
        return response

    def get_authorization_field(self, name: str) -> AuthorizationField:
        http_request_parameters = self.build_request_parameters()
        response = get_authorization_field(http_request_parameters, name)
        return response

    def update_authorization_field(
        self,
        name: str,
        data_element: Optional[str] = None,
        check_table: Optional[str] = None,
        transport: Optional[str] = None,
    ) -> bool:
        """Change an authorization field. Arguments left at None keep their value,
        check_table="" removes the check table.
        """
        http_request_parameters = self.build_request_parameters()
        response = update_authorization_field(
            http_request_parameters,
            name,
            self.username,
            self.language,
            transport,
            data_element,
            check_table,
        )
        return response

    def create_enhancement_spot(
        self,
        name: str,
        package: str,
        description: str,
        badis: List[BadiDefinition],
        transport: Optional[str] = None,
        activate: bool = True,
    ) -> bool:
        """Create an enhancement spot with BAdI definitions and activate it.

        e.g. badis=[{"name": "ZBADI_CHECK", "interface": "ZIF_CHECK",
        "single_use": False, "fallback_class": "",
        "filters": [{"name": "PLANT", "type": "C", "data_element": "WERKS_D"}]}]
        The interfaces have to exist and include IF_BADI_INTERFACE.
        Its uri is /sap/bc/adt/enhancements/enhsxsb/<name in lower case>.
        """
        http_request_parameters = self.build_request_parameters()
        response = create_enhancement_spot(
            http_request_parameters,
            name,
            package,
            description,
            self.username,
            badis,
            self.language,
            transport,
            activate,
        )
        return response

    def get_enhancement_spot(self, name: str) -> EnhancementSpot:
        """Read an enhancement spot with its BAdI definitions (interface, filters, ...)."""
        http_request_parameters = self.build_request_parameters()
        response = get_enhancement_spot(http_request_parameters, name)
        return response

    def create_enhancement_implementation(
        self,
        name: str,
        package: str,
        description: str,
        spot: str,
        implementations: List[BadiImplementation],
        transport: Optional[str] = None,
        activate: bool = True,
    ) -> bool:
        """Create an enhancement implementation with BAdI implementations and activate it.

        e.g. implementations=[{"name": "ZBADI_CHECK_1000", "badi": "ZBADI_CHECK",
        "implementing_class": "ZCL_CHECK_1000", "active": True,
        "filters": [{"filter": "PLANT", "value": "1000"}]}]
        A flat list of filter conditions must all match; a list of lists is a list of
        alternatives. A condition is {"filter", "comparator" (default =), "value"} or
        a range {"filter", "low", "high"}.
        Its uri is /sap/bc/adt/enhancements/enhoxhb/<name in lower case>.
        """
        http_request_parameters = self.build_request_parameters()
        response = create_enhancement_implementation(
            http_request_parameters,
            name,
            package,
            description,
            self.username,
            spot,
            implementations,
            self.language,
            transport,
            activate,
        )
        return response

    def get_enhancement_implementation(self, name: str) -> EnhancementImplementation:
        http_request_parameters = self.build_request_parameters()
        response = get_enhancement_implementation(http_request_parameters, name)
        return response

    def update_enhancement_implementation(
        self,
        name: str,
        implementations: Optional[List[BadiImplementation]] = None,
        description: Optional[str] = None,
        transport: Optional[str] = None,
        activate: bool = True,
    ) -> bool:
        """Change an enhancement implementation and activate it.

        implementations replaces all BAdI implementations; None keeps them.
        """
        http_request_parameters = self.build_request_parameters()
        response = update_enhancement_implementation(
            http_request_parameters,
            name,
            self.username,
            implementations,
            description,
            self.language,
            transport,
            activate,
        )
        return response

    def create_table_type(
        self,
        name: str,
        package: str,
        description: str,
        row_type: Optional[str] = None,
        data_type: Optional[str] = None,
        length: int = 0,
        decimals: int = 0,
        transport: Optional[str] = None,
        activate: bool = True,
    ) -> bool:
        """Create a standard table type and activate it."""
        http_request_parameters = self.build_request_parameters()
        response = create_table_type(
            http_request_parameters,
            name,
            package,
            description,
            self.username,
            row_type,
            data_type,
            length,
            decimals,
            self.language,
            transport,
            activate,
        )
        return response

    def create_service_binding(
        self,
        name: str,
        package: str,
        description: str,
        service_definition: str,
        binding_type: str = "ODATA",
        version: str = "V4",
        category: ServiceBindingCategories = "ui",
        transport: Optional[str] = None,
    ) -> bool:
        http_request_parameters = self.build_request_parameters()
        response = create_service_binding(
            http_request_parameters,
            name,
            package,
            description,
            self.username,
            service_definition,
            binding_type,
            version,
            category,
            self.language,
            transport,
        )
        return response

    def get_service_binding(self, name: str) -> ServiceBinding:
        """Read a service binding, with the URLs of its services if it is published."""
        http_request_parameters = self.build_request_parameters()
        response = get_service_binding(http_request_parameters, name)
        return response

    def publish_service_binding(self, name: str) -> List[str]:
        """Publish an activated OData V2 or V4 service binding locally.

        Returns the service URLs, e.g.
        ["/sap/opu/odata4/sap/zui_travel/srvd/sap/ztravel/0001/"]
        """
        http_request_parameters = self.build_request_parameters()
        response = publish_service_binding(http_request_parameters, name)
        return response

    def unpublish_service_binding(self, name: str) -> bool:
        http_request_parameters = self.build_request_parameters()
        response = unpublish_service_binding(http_request_parameters, name)
        return response

    def create_number_range_object(
        self,
        name: str,
        package: str,
        description: str,
        number_length_domain: str,
        percent_warning: float = 10.0,
        buffering: Buffering = "none",
        buffered_numbers: int = 0,
        subobject_data_element: str = "",
        transport: Optional[str] = None,
        activate: bool = True,
    ) -> bool:
        """Create a number range object and activate it.

        number_length_domain is a NUMC or CHAR domain that sets the length of the
        numbers, e.g. NUM10. ADT can't maintain intervals, they have to be created in
        ABAP (CL_NUMBERRANGE_INTERVALS). An object with intervals can't be deleted.
        Its uri is /sap/bc/adt/numberranges/objects/<name in lower case>.
        """
        http_request_parameters = self.build_request_parameters()
        response = create_number_range_object(
            http_request_parameters,
            name,
            package,
            description,
            self.username,
            number_length_domain,
            percent_warning,
            buffering,
            buffered_numbers,
            subobject_data_element,
            self.language,
            transport,
            activate,
        )
        return response

    def create_lock_object(
        self,
        name: str,
        package: str,
        description: str,
        primary_table: str,
        lock_mode: str = "E",
        secondary_tables: Optional[List[LockTable]] = None,
        parameters: Optional[List[Union[str, Dict[str, Any]]]] = None,
        allow_rfc: bool = False,
        transport: Optional[str] = None,
        activate: bool = True,
    ) -> bool:
        """Create a lock object and activate it, which generates ENQUEUE_<name> and DEQUEUE_<name>.

        The name starts with E (EZ... for customer objects). lock_mode: E write, S shared, X exclusive.
        secondary_tables: tables linked to the primary table by a foreign key, e.g.
        [{"table": "ZITEM", "lock_mode": "S"}]. parameters: the lock arguments, field names of the primary
        table or {"name", "table", "field"}; left out, SAP takes the primary table's key fields.
        Its uri is /sap/bc/adt/ddic/lockobjects/sources/<name in lower case>.
        """
        http_request_parameters = self.build_request_parameters()
        response = create_lock_object(
            http_request_parameters,
            name,
            package,
            description,
            self.username,
            primary_table,
            lock_mode,
            secondary_tables,
            parameters,
            allow_rfc,
            self.language,
            transport,
            activate,
        )
        return response

    def get_lock_object(self, name: str) -> LockObject:
        """A lock object's tables, lock modes, lock parameters and generated function modules."""
        http_request_parameters = self.build_request_parameters()
        response = get_lock_object(http_request_parameters, name)
        return response

    def create_job_catalog_entry(
        self,
        name: str,
        package: str,
        description: str,
        class_name: str,
        parameters: Optional[List[Dict[str, Any]]] = None,
        transport: Optional[str] = None,
        activate: bool = True,
    ) -> bool:
        """Create an application job catalog entry for a class implementing IF_APJ_DT_EXEC_OBJECT and
        IF_APJ_RT_EXEC_OBJECT, and activate it.

        SAP adds the class's parameters; parameters sets their screen settings, e.g.
        [{"name": "P_ID", "mandatory": True}] (the titles come from the class).
        Its uri is /sap/bc/adt/applicationjob/catalogs/<name in lower case>.
        """
        http_request_parameters = self.build_request_parameters()
        response = create_job_catalog_entry(
            http_request_parameters,
            name,
            package,
            description,
            self.username,
            class_name,
            parameters,
            self.language,
            transport,
            activate,
        )
        return response

    def get_job_catalog_entry(self, name: str) -> JobCatalogEntry:
        http_request_parameters = self.build_request_parameters()
        response = get_job_catalog_entry(http_request_parameters, name)
        return response

    def create_job_template(
        self,
        name: str,
        package: str,
        description: str,
        catalog_entry: str,
        parameters: Optional[Dict[str, ParameterValue]] = None,
        transport: Optional[str] = None,
        activate: bool = True,
    ) -> bool:
        """Create an application job template for an active job catalog entry and activate it.

        parameters: values of the entry's parameters, a single value ({"P_ID": "A1"}) or a list of ranges
        ({"S_ID": [{"sign": "I", "option": "BT", "low": "A", "high": "C"}]}).
        CL_APJ_RT_API=>SCHEDULE_JOB schedules a job from the template.
        Its uri is /sap/bc/adt/applicationjob/templates/<name in lower case>.
        """
        http_request_parameters = self.build_request_parameters()
        response = create_job_template(
            http_request_parameters,
            name,
            package,
            description,
            self.username,
            catalog_entry,
            parameters,
            self.language,
            transport,
            activate,
        )
        return response

    def get_job_template(self, name: str) -> JobTemplate:
        http_request_parameters = self.build_request_parameters()
        response = get_job_template(http_request_parameters, name)
        return response

    def create_application_log_object(
        self,
        name: str,
        package: str,
        description: str,
        subobjects: Optional[List[LogSubobject]] = None,
        transport: Optional[str] = None,
        activate: bool = True,
    ) -> bool:
        """Create an application log object with subobjects, e.g. [{"name": "RUN", "description": "Runs"}],
        and activate it. CL_BALI_LOG writes logs for it.
        Its uri is /sap/bc/adt/applicationlog/objects/<name in lower case>.
        """
        http_request_parameters = self.build_request_parameters()
        response = create_application_log_object(
            http_request_parameters,
            name,
            package,
            description,
            self.username,
            subobjects,
            self.language,
            transport,
            activate,
        )
        return response

    def get_application_log_object(self, name: str) -> ApplicationLogObject:
        http_request_parameters = self.build_request_parameters()
        response = get_application_log_object(http_request_parameters, name)
        return response
