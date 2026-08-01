# TC — Tareas y comentarios

## TC-T01 Crear tarea
- `tests/test_tareas_api.py::test_create_tarea`

## TC-T02 Listar paginado
- `tests/test_tareas_api.py::test_list_tareas_paginated`

## TC-T03 Marcar DONE
- `tests/test_tareas_api.py::test_mark_tarea_done`

## TC-T04 Comentarios
- Crear tarea · POST comentario · GET lista incluye body
- `tests/test_tareas_api.py::test_add_and_list_comentarios`

## TC-T07 Renombrar tarea
- PATCH título · listado refleja nuevo nombre
- `tests/test_tareas_api.py::test_rename_tarea`

## TC-T08 Último comentario en listado
- Agregar comentarios · GET `/api/v1/tareas` incluye `last_comment` del más reciente
- `tests/test_tareas_api.py::test_list_includes_last_comment`

## TC-T05 UI lista
- `tests/test_tareas_ui.py::test_index_renders_tareas`

## TC-T06 UI detalle
- `tests/test_tareas_ui.py::test_detalle_con_comentarios`

## TC-T09 DONE sin editar nombre
- Tarea DONE · detalle sin “Editar nombre”
- `tests/test_tareas_ui.py::test_done_hides_edit_title`
- `tests/test_tareas_ui.py::test_cannot_rename_done_tarea`

## TC-T10 Cambiar estado en detalle
- POST `/tareas/{id}/status` · muestra En curso
- `tests/test_tareas_ui.py::test_ui_change_status`

## TC-T11 Prioridad solo Alta/Baja
- POST API con P2_MEDIUM → 422
- `tests/test_tareas_ui.py::test_reject_legacy_priority`
