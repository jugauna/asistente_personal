# TC — Tareas, recordatorios y comentarios

## TC-T01 Crear tarea
- Dado usuario autenticado · Cuando POST tarea kind=TASK · Entonces 201 y aparece en listado
- `tests/test_tareas_api.py::test_create_tarea`

## TC-T02 Listar paginado
- `tests/test_tareas_api.py::test_list_tareas_paginated`

## TC-T03 Marcar DONE
- `tests/test_tareas_api.py::test_mark_tarea_done`

## TC-T04 Comentarios
- `tests/test_tareas_api.py::test_add_and_list_comentarios`

## TC-T07 Renombrar tarea
- `tests/test_tareas_api.py::test_rename_tarea`

## TC-T08 Último comentario en listado
- `tests/test_tareas_api.py::test_list_includes_last_comment`

## TC-T05 UI lista
- Inicio con filtro Pendientes; badges de tipo
- `tests/test_tareas_ui.py::test_index_renders_tareas`
- `tests/test_tareas_ui.py::test_index_defaults_to_pending`

## TC-T06 UI detalle
- `tests/test_tareas_ui.py::test_detalle_con_comentarios`

## TC-T09 DONE sin editar nombre
- `tests/test_tareas_ui.py::test_done_hides_edit_title`
- `tests/test_tareas_ui.py::test_cannot_rename_done_tarea`

## TC-T10 Cambiar estado en detalle
- `tests/test_tareas_ui.py::test_ui_change_status`

## TC-T11 Prioridad solo Alta/Baja
- `tests/test_tareas_ui.py::test_reject_legacy_priority`

## TC-T12 Crear recordatorio
- Dado autenticado · Cuando POST kind=REMINDER con recurrence · Entonces 201 y next_due_at
- `tests/test_tareas_api.py::test_create_recordatorio`

## TC-T13 Cumplir ocurrencia
- Dado recordatorio · Cuando POST completar-ocurrencia · Entonces next_due_at avanza y status sigue PENDING
- `tests/test_tareas_api.py::test_completar_ocurrencia`

## TC-T14 Comentario bloqueado en DONE
- Dado tarea DONE · Cuando POST comentario · Entonces 422
- `tests/test_tareas_api.py::test_cannot_comment_done_tarea`
- `tests/test_tareas_ui.py::test_done_hides_comentario_form`

## TC-T15 DONE desde detalle → inicio
- Dado detalle de tarea · Cuando POST status=DONE · Entonces redirect `/?status=PENDING`
- `tests/test_tareas_ui.py::test_done_from_detalle_goes_home`

## TC-T16 Fecha de registro visible
- Lista y detalle muestran created_at
- `tests/test_tareas_ui.py::test_shows_created_at`
