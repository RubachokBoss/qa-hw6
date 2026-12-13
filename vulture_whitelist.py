from ru.hse.client.Client import Client
from ru.hse.client.ApiClient import ApiClient
from javaobj import JavaClass, JavaObject

# Public API used by consumers outside src.
Client.get_account_manager
ApiClient.ping

# javaobj reads these fields when writing a Java class descriptor.
JavaClass.name
JavaClass.serialVersionUID
JavaClass.flags
JavaClass.superclass
JavaClass.fields_names
JavaClass.fields_types
JavaObject.classdesc
